# Self-critique re-check — prompt template v2

A/B variant against `self_critique_prompt_template.md` ("v1"), same model
(`gpt-4.1-mini-2025-04-14`), same temperature (0), same hook point and same input data.
Written after v1 live-tested at **0/11 (0%)** hallucination catch rate across all 33
warnings (see `dry_run_findings.md`) — this version targets two specific, identifiable
flaws in v1's wording, not a vague "try harder" rewording.

## What changed and why

1. **v1 said:** *"Do not introduce new facts that were not already present in the material
   above."* This was meant to stop the model from inventing unverifiable claims, but it
   also explicitly forbids applying general language/library semantics the model already
   knows (Java auto-widening, regex quantifier behavior, pass-by-value) unless that exact
   fact happens to be quoted in the fetched rule doc. At least 3 of the 11 hallucination
   cases (138 — Java cast, 268 — regex quantifier, 201 — pass-by-value) are only catchable
   *by* applying that kind of general knowledge to the quoted code, not by finding a
   contradiction purely within the trace text. v1's wording told the model not to do the
   one thing needed to catch them. **v2 explicitly allows and requires this**, with an
   auditability requirement (name the specific fact being relied on).

2. **v1 asked one holistic question:** *"does anything contradict anything?"*, with the
   proposed verdict and reason sitting right next to the evidence. Every v1 `KEEP`
   rationale read like a narrative-consistency check ("these claims all hang together")
   rather than an independent per-claim verification. **v2 forces an itemized audit**: list
   every decisive claim first, verify each one individually against the quoted evidence (or
   general knowledge, per #1) before any verdict is allowed, and treat "I can't point to the
   specific line/fact that makes this true" as its own category rather than defaulting to
   "consistent."

Both changes are testable on the *same* model and the *same* warnings as v1 — if the catch
rate improves without the control-set regression rate increasing, that's evidence the
mechanism's failure was prompt wording, not an inherent model limitation. If it doesn't
improve, that's evidence for the harder architectural pivot in `dry_run_findings.md`
(blind re-derivation).

---

```text
You are reviewing a verdict that was just produced by a static-analysis warning classifier,
before it is sent to a repair step.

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

## Your task — two steps, in order

STEP 1 — Extract and audit every decisive claim.
A "decisive claim" is any statement in the three answers or the reason that, if false,
would flip the verdict (True Positive <-> False Positive). List each one, numbered. For
each, independently verify it against ONE of these two sources — name which one you used:

  (a) a specific line or passage in the "Rule documentation" or "Code and other evidence"
      sections above — quote it; or
  (b) a well-established programming-language or library semantics fact you already know
      (e.g., how Java widening conversions, operator precedence, pass-by-value for object
      references, or a specific regex quantifier behave) — state the fact explicitly and
      show the step-by-step reasoning that applies it to the quoted code, don't just assert
      a conclusion.

Mark each claim one of:
  VERIFIED      — source (a) or (b) above actually supports the claim as stated.
  CONTRADICTED  — source (a) or (b) above shows the claim is false.
  UNVERIFIABLE  — neither source (a) nor (b) lets you confirm or deny it; you are not
                  permitted to default this to VERIFIED just because it sounds plausible.

Do not skip this step or merge it with step 2. A claim you cannot point to a specific quote
or a specific named semantics fact for must be UNVERIFIABLE, not VERIFIED.

STEP 2 — Decide, based only on step 1's markings.
  - If every decisive claim is VERIFIED: KEEP.
  - If any decisive claim is CONTRADICTED: FLIP (state the opposite verdict).
  - If no claim is CONTRADICTED but one or more are UNVERIFIABLE: ABSTAIN.

## Respond in exactly this format

CLAIMS:
1. <claim> — <VERIFIED/CONTRADICTED/UNVERIFIABLE> — <quote or named semantics fact + reasoning>
2. <claim> — <VERIFIED/CONTRADICTED/UNVERIFIABLE> — <quote or named semantics fact + reasoning>
(continue for every decisive claim found)

DECISION: KEEP | FLIP | ABSTAIN
RATIONALE: <one or two sentences, referencing the claim number(s) that drove the decision>
```
