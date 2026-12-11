# Blind re-derivation — prompt template v2

A/B variant against `blind_rederivation_prompt_template.md` ("v1"), same model
(`gpt-4.1-mini-2025-04-14`), same temperature (0), same evidence extraction
(`extract_raw_evidence()` — zero leakage of the original agent's answers, verified by
manual inspection). v1 live-tested at 9/11 (81.8%) hallucination catch rate but **10/11
(90.9%) regression rate within the `FP`-verdict population** — see `dry_run_findings.md`.

## What changed and why

Reading all 9 real regressions' reasoning text (not the 2 that look like unrelated factual
errors, ids 23/168), a precise, consistent pattern emerged: the model's own answer
acknowledges the code is intentional for a specific reason, then overrides that conclusion
anyway because *some* rewrite is technically imaginable — e.g. instance 105, verbatim:
*"it is an intentional and necessary design decision for the library's functionality,
**though a fix might be possible** with substantial redesign"* → still verdicted `TP`.

The root cause traces to Question 3's own canonical wording (kept verbatim from
`code_cure_agent/agent_config_and_prompt_files/classification_prompt_files/questions_prompt_parts/question_3_text.md`
in v1, on purpose, for fidelity to the real task): *"If there is some way to fix the
violation, even if it requires multiple changes over multiple files, then fixing it should
be preferred."* Almost any code can be rewritten *somehow* — renamed, refactored,
redesigned — so answering this literally, without weighing it against the specific reason
Question 2 identified for the intentional design, defaults toward `TP`.

**v2 adds one explicit grounding step between Question 2 and Question 3**: before asking
whether a fix is possible, it requires stating the specific reason (if any) Question 2
identified for intentional design, and then requires that Question 3's answer explicitly
address whether a fix would compromise *that specific reason* — not just whether a fix is
syntactically imaginable. It also explicitly lists "best practice," "improves readability,"
"follows convention" as insufficient grounds to override an identified intentional design,
reserving override only for a concrete correctness, security, or functional defect the
design fails to address.

This does **not** touch the hallucination-catching side of the mechanism (which already
works at 81.8%) — it only tightens Question 3's evaluation, targeting the regression side.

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

## Question 2.5 (required before answering Question 3)
If your answer to Question 2 identifies a specific, concrete reason the code was
intentionally written this way (a functional requirement, a test-stub pattern, a documented
design constraint, an established convention used elsewhere in this codebase, etc.), state
that reason in one sentence. If Question 2 found no such reason (i.e. the violation looks
like an oversight or error), write "No specific intentional reason identified."

## Question 3
{question_3_text}

**Important calibration for Question 3:** "a fix is possible" means a fix exists that does
NOT compromise the specific reason you stated in Question 2.5. It does NOT mean merely that
some syntactic rewrite is imaginable. The following are NOT sufficient grounds on their own
to override an identified intentional reason and conclude a fix "should be preferred":
  - "it would be better practice"
  - "it improves readability or clarity"
  - "it follows naming/style conventions"
  - "a fix is technically possible with enough redesign"
Overriding an identified intentional reason requires a concrete correctness, security, or
functional defect that the intentional design fails to actually address -- name it
specifically if you are overriding. If you cannot name a specific defect beyond general
best-practice preference, the violation should be treated as NOT fixable without
compromising the intentional design, i.e. False Positive.

If Question 2.5 found no specific intentional reason (an oversight/error), this calibration
note does not apply -- evaluate fixability normally.

## Your task
Answer all three questions (and 2.5) based only on the evidence above and your own knowledge
of programming language/library semantics. Then give a final verdict: TP (True Positive —
the violation is real and should be fixed) or FP (False Positive — should not be fixed /
suppressed).

Respond in exactly this format:

ANSWER_1: <your answer to question 1>
ANSWER_2: <your answer to question 2>
ANSWER_2_5: <the specific intentional reason, or "No specific intentional reason identified">
ANSWER_3: <your answer to question 3, explicitly addressing whether a fix compromises the Question 2.5 reason>
VERDICT: TP | FP
REASON: <one or two sentences>
```
