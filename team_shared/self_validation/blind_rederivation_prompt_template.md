# Blind re-derivation — prompt template

The structural pivot proposed in `dry_run_findings.md` after both post-hoc critique
prompts (v1, v2) live-tested at 0% hallucination catch rate. Model:
`gpt-4.1-mini-2025-04-14`, temperature 0.

**The one thing this call is never shown: the original agent's Q1-Q3 answers, verdict, or
reason.** It only sees the raw, un-opinionated evidence (rule documentation + quoted code +
references) via `extract_raw_evidence()` in `self_critique.py`, which strips out
`answer_question`/`give_final_verdict` tool calls and their results from the warning's
`*_prompt_history` file. Verified by manual inspection (instance 262) that the stripped
evidence contains zero trace of the original agent's conclusions — see the "leak check" in
chat history / commit log for that verification.

The three questions below are the exact, verbatim canonical question text (including the
few-shot examples) from
`code_cure_agent/agent_config_and_prompt_files/classification_prompt_files/questions_prompt_parts/`
— the same questions, same framing, same difficulty the original agent was asked. The only
difference from the original run is that this call has never seen anyone's answer to them,
including its own.

**Comparison logic (computed in `self_critique.py`, not by the model):**
- If this independent verdict **agrees** with the original verdict: keep the original
  (cheap, matches current safe behavior).
- If it **disagrees**: flag for a third, tie-breaking call or human review (per `DESIGN.md`'s
  mechanism description) — this experiment reports the disagreement and which one matches
  the true label, but does not yet implement an automated tie-break.

---

```text
You are independently classifying a static-analysis warning from scratch. You have not seen
any prior analysis of this warning — answer based only on the evidence below and your own
reasoning.

## Rule
{rule_key}: {rule_name}

## Evidence gathered (rule documentation, quoted code, and any references)
{raw_evidence}

## Question 1
{question_1_text}

## Question 2
{question_2_text}

## Question 3
{question_3_text}

## Your task
Answer all three questions based only on the evidence above and your own knowledge of
programming language/library semantics. Then give a final verdict: TP (True Positive —
the violation is real and should be fixed) or FP (False Positive — should not be fixed /
suppressed).

Respond in exactly this format:

ANSWER_1: <your answer to question 1>
ANSWER_2: <your answer to question 2>
ANSWER_3: <your answer to question 3>
VERDICT: TP | FP
REASON: <one or two sentences>
```
