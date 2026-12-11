# Self-critique re-check — prompt template

Sent once per warning, immediately after the classification sub-agent's first verdict,
before repair begins. Model: `gpt-4.1-mini-2025-04-14` (same as the paper and this repo's
default — do not switch models mid-experiment). Temperature 0.

The `{...}` placeholders are filled from the same data available at the `give_final_verdict`
hook (see `DESIGN.md` §2): the three answered questions, the proposed verdict, and the
proposed reason. Where available, the fetched rule documentation and any quoted code/tool
results from the trace are also included, since those are exactly the "evidence already in
context" the hallucination definition refers to.

---

```text
You are reviewing a verdict that was just produced by a static-analysis warning classifier,
before it is sent to a repair step. Your only job is to check the verdict for
self-contradiction. You are NOT being asked to re-investigate the warning from scratch, and
you are NOT being asked whether you personally agree with a judgment call. You are being
asked one narrow question:

Does any decisive claim in the stated reasoning contradict a fact that is already present in
the material below (the fetched rule documentation, the quoted code, or an earlier answer in
this same reasoning)?

A "decisive claim" is one that, if false, would flip the verdict (True Positive <-> False
Positive).

## Rule
{rule_key}: {rule_name}

## Rule documentation fetched during classification
{rule_doc_text}

## Code and other evidence read during classification
{quoted_trace_evidence}

## The three answered questions
Question 1: {question_1_text}
Answer: {question_1_answer}

Question 2: {question_2_text}
Answer: {question_2_answer}

Question 3: {question_3_text}
Answer: {question_3_answer}

## Proposed final verdict
{verdict}

## Proposed reason
{reason}

## Your task
Check only for self-contradiction, as defined above. Do not introduce new facts that were
not already present in the material above. If you cannot find the needed facts to check a
claim in the material above, say so explicitly — do not guess.

Respond in exactly this format:

DECISION: KEEP | FLIP | ABSTAIN
CONTRADICTION: <quote the specific contradicting evidence and the specific decisive claim it
contradicts, or "none found">
RATIONALE: <one or two sentences>

- KEEP: no contradiction found; the original verdict stands.
- FLIP: a decisive claim is contradicted by evidence already present above; state the
  opposite verdict in your rationale.
- ABSTAIN: you suspect a problem but the material above is insufficient to confirm a
  contradiction (do not guess at facts outside what's given).
```

---

## Why this wording

- Explicitly scopes the model to **re-reading**, not re-investigating — this is what keeps
  the mechanism cheap (one extra call, not another 20-cycle agent loop) and keeps it
  targeted at the hallucination failure mode specifically (see `DESIGN.md` §1).
- The `ABSTAIN` option exists so the mechanism doesn't force a flip on cases like the
  "insufficient context" bucket, where no contradiction exists to find — those should come
  back `KEEP` or `ABSTAIN`, not a confident wrong `FLIP`.
- Asking for a verbatim contradiction quote makes the mechanism's reasoning auditable, the
  same way the faithfulness rubric (`team_shared/faithfulness_rubric/rubric.md`) requires a
  decisive-claim quote rather than a bare label.
