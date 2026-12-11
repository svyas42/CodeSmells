# Self-Validation Mechanism — Design

**Workstream:** Person D, RQ4 ("Does self-validation improve accuracy over the single-pass
baseline?"). Builds on the 11 hallucination + 22 control warnings identified in
`team_shared/Retracing/` and the faithfulness rubric in `team_shared/faithfulness_rubric/`.

**Status:** mechanism designed, hook point located in code, two architectures live-tested on
all 33 warnings (`gpt-4.1-mini-2025-04-14`): (1) post-hoc self-critique (safe, useless —
0/11 corrected, 0/22 regressed, never disagrees with its own prior verdict) and (2) blind
re-derivation v1 (effective, risky — 82% hallucination catch rate, 55% control regression
rate). A targeted v2 fix for the regression bias, now tested on the full 33-warning set,
cuts the regression rate to 36% but also slightly reduces the catch rate to 73% — it trades
which cases it fixes rather than strictly improving on v1.

**Final recommendation (decided): do not auto-wire either version.** Both blow through the
near-zero regression guardrail below by a wide margin, and the real population is ~24:1
correct-to-hallucination, not the 2:1 of this evaluation set, so even v2 would cost more than
it saves at realistic scale. Use disagreement on FP-verdict warnings only as a human-review
flag instead of an auto-override. Full reasoning: `FINAL_RECOMMENDATION.md`. See
`dry_run_findings.md` for the full writeup, the diagnosed root causes, and the three distinct
remaining failure modes (confirmed unaffected by v2).

---

## 1. Failure modes this mechanism can and cannot address

Per the paper's §4.5.4 and the team's own re-labeling of the 24 misclassifications
(`team_shared/Retracing/all_24_misclassifications.csv`):

| Failure mode | Can a self-critique re-check plausibly fix it? |
|---|---|
| **Hallucination** — verdict contradicts a fact already in the agent's own trace | **Yes.** The fact is already there; the mechanism just needs to re-read it. |
| **Shallow context** — the needed fact was never gathered (e.g. JDK source) | **No.** Re-checking the same trace surfaces nothing new. |
| **Vague rule docs** — the fetched documentation itself is imprecise | **No, or only partially.** No amount of re-reading fixes an imprecise source. |
| **Other / convention** — developer convention the model disagrees with | **No.** This is a disagreement about judgment, not a factual contradiction. |

This mechanism is scoped to the **hallucination** bucket only. It is evaluated against the
11-warning hallucination set, with the 22 sound controls used to check it does not also flip
correct verdicts.

---

## 2. Exact hook point in the codebase

The classification sub-agent's verdict becomes final here:

```
code_cure_agent/agent_core/commands/classification_tasks.py
```

- `give_final_verdict(verdict, reason, agent)` (lines 61–81) parses the verdict, stores
  `agent.final_verdict_reason`, writes `Final Verdict:` + `Reason:` to the
  `*_classification_result` file, and returns `"Final verdict submitted:" + classification`.
- The caller, `code_cure_agent/agent_core/agents/agent.py`, line 110:
  ```python
  if command_name == "give_final_verdict" and str(command_result).startswith("Final verdict submitted:"):
      self.update_prompt_state(str(command_result).endswith("TP"))
  ```
  immediately switches the agent's state to `fix_tp` or `fix_fp`. **This is the point of no
  return** — once `update_prompt_state` runs, the verdict feeds the repair sub-agent with no
  further check.

**What is available at that moment, before `update_prompt_state` runs:**

- `agent.question_answers` — the three answered Q&A pairs (`answer_question` in the same
  file, lines 14–41), i.e. the agent's own stated reasoning.
- `agent.history` — the full `ChatSequence`: every tool call and tool result the agent saw
  (rule doc text, read code lines, `find_definition`/`find_references` results).
- `verdict`, `reason` — the proposed final label and its natural-language justification,
  as local variables inside `give_final_verdict` before anything is written.

**Design choice:** insert the self-critique call *inside* `give_final_verdict`, before the
`return` statement, gated behind an environment flag (`ENABLE_SELF_VALIDATION=1`) so the
baseline agent is unaffected when the flag is unset. This repo does not modify
`classification_tasks.py` yet — the hook is prototyped standalone in `self_critique.py`
against *already-saved* trace logs, so it can be validated at zero cost before touching the
agent's source.

---

## 3. Mechanism candidates considered

| Candidate | Verdict |
|---|---|
| **Majority vote across repeats** | Rejected as D's primary contribution — this is exactly Person B's self-consistency output; implementing it here would duplicate, not add. |
| **Self-critique re-check** (chosen) | The agent is shown its own Q&A answers, verdict, and reason, and asked to flag any claim that contradicts evidence already in that same material — before repair starts. Operationalizes the hallucination definition directly (§4.5.4: "contradicts indications already available"). |
| **Confidence-gated re-verification** | Rejected as primary — defining a trustworthy confidence signal from this model/SDK (`openai==0.27.8`, no logprobs plumbing in `agent_core`) is itself an open problem, and it only decides *whether* to re-check, not *how*. Noted as a possible later optimization: only pay for self-critique when a cheap confidence proxy is low. |

**Chosen: self-critique re-check**, run once per warning immediately after the first
verdict, before repair begins.

---

## 4. The "does it help?" metric (locked before any live call)

For each warning in the 33-warning evaluation set:

| Column | Meaning |
|---|---|
| `original_verdict` | What `give_final_verdict` produced on the first pass. |
| `self_critique_decision` | `KEEP` / `FLIP` / `ABSTAIN` from the mechanism. |
| `final_verdict` | `original_verdict`, overridden by the flip if `FLIP`. |
| `true_label` | From the paper's manual inspection (`teammate_warning_subset.csv`). |
| `corrected` | `yes` if `original_verdict` was wrong and `final_verdict` is now right. |
| `regressed` | `yes` if `original_verdict` was right and `final_verdict` is now wrong. |

**Primary metric:** `corrected / 11` on the hallucination set (catch rate).
**Guardrail metric:** `regressed / 22` on the control set — must stay at 0, or very close to
it, for the mechanism to be worth its extra cost.

---

## 5. What this is not

- Not a repeat of Person B's majority vote.
- Not applied to the 13 non-hallucination misclassifications (vague docs / shallow context /
  other) — the mechanism is not expected to fix those, and scoring it against them would
  understate its value for the failure mode it actually targets.
- Not yet wired into the live agent (`classification_tasks.py` is untouched). The dry run in
  `dry_run_results.csv` and `dry_run_findings.md` runs entirely against *already-saved* logs.
