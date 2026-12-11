# RQ2 Results: Self-Consistency vs. Correctness

**Experiment 1 data:** 33 / 33 warnings, repeats per warning: 5.

Setup: final-turn replay of each warning's exact original prompt to gpt-4.1-mini-2025-04-14 at temperature 0 (the agent's own setting). Measures stability of the final decision given fixed, previously gathered context, not of the full agent pipeline.

## Agreement rate by group (Experiment 1)

| Group | Agent verdict | Truth | n | Mean agreement | Fully stable (100%) | Unstable (<100%) | Majority = original verdict |
|---|---|---|---|---|---|---|---|
| hallucination | FP | TP | 11 | 100.0% | 11 | 0 | 11/11 |
| sound_FP | FP | FP | 11 | 98.2% | 10 | 1 | 10/11 |
| sound_TP | TP | TP | 11 | 100.0% | 11 | 0 | 11/11 |

## Comparisons

### A. Hallucination vs. sound-FP

*Does low consistency predict a wrong verdict? (Both groups predicted FP, so predicted class is held fixed.)*

- Mean agreement: hallucination 100.0% vs sound_FP 98.2% (difference +1.8%); exact permutation test p = 1.000.
- Unstable warnings: hallucination 0/11 vs sound_FP 1/11; Fisher's exact p = 1.000.

### B. Sound-TP vs. sound-FP

*Does consistency differ by predicted class alone? (Both groups correct, so correctness is held fixed.)*

- Mean agreement: sound_TP 100.0% vs sound_FP 98.2% (difference +1.8%); exact permutation test p = 1.000.
- Unstable warnings: sound_TP 0/11 vs sound_FP 1/11; Fisher's exact p = 1.000.

**How to read A and B together:** a gap in A *without* a comparable gap in B is the pattern that would support consistency as an error signal. A gap in both would suggest the agent is just less stable on one class, and A's gap could be a class effect in disguise.

With n = 11 per group and agreement measured over 5 repeats, these tests have low power: a non-significant result means "no evidence of a difference at this sample size", not "no difference".

## Paraphrase sensitivity (Experiment 2)

Flip = paraphrased-prompt majority verdict differs from the Experiment 1 (original wording) majority verdict for the same warning.

| Group | Variant | n | Flips | Flips among Exp-1-stable warnings | Majority correct |
|---|---|---|---|---|---|
| hallucination | v1_lexical | 11 | 0 | 0/11 | 0/11 |
| hallucination | v2_restructure | 11 | 0 | 0/11 | 0/11 |
| sound_FP | v1_lexical | 11 | 1 | 1/10 | 11/11 |
| sound_FP | v2_restructure | 11 | 0 | 0/10 | 10/11 |
| sound_TP | v1_lexical | 11 | 0 | 0/11 | 11/11 |
| sound_TP | v2_restructure | 11 | 0 | 0/11 | 11/11 |

Note: warnings 77, 202 reached the final step before all three questions were answered, so only the questions present were paraphrased.

## Combined stability across all calls (Exp 1 + Exp 2)

| Group | Calls | Verdict counts | Warnings with any disagreement |
|---|---|---|---|
| hallucination | 121 | FP 121 | none |
| sound_FP | 121 | FP 112, TP 9 | 21 (FP 3, TP 8); 105 (FP 10, TP 1) |
| sound_TP | 121 | TP 121 | none |

## Verdict vs. the agent's own recorded Q3 answer

Q3 asks whether the violation can be fixed without breaking important functionality. Its recorded answer is part of the fixed context every replay sees.

| Group | Q3 answered "No" | Q3 answered "Yes" | Other / not reached |
|---|---|---|---|
| hallucination | 10 | 0 | 1 |
| sound_FP | 8 | 1 | 2 |
| sound_TP | 0 | 11 | 0 |

## Warning #22 (motivating example)

- Experiment 1: outcomes `FP|FP|FP|FP|FP` over 5 repeats, agreement 100%, majority FP (original agent: FP, ground truth: TP).
- Experiment 2 (v1_lexical): outcomes `FP|FP|FP`, majority FP.
- Experiment 2 (v2_restructure): outcomes `FP|FP|FP`, majority FP.

Use these numbers to finish `motivating_example_warning_22.md` and its slide.

## Scope of the conclusion (careful-conclusion caveat)

All 11 known hallucination cases in our evaluation set are in the same direction: the agent said **FP** (suppress) on warnings whose ground truth is **TP** (should be fixed). There are no TP-direction hallucinations (agent says TP, truth FP) in the set. Whatever Comparison A shows, positive or null, therefore holds only for **false-FP errors**. It says nothing about whether self-consistency would or would not flag wrong TP verdicts, and we make no symmetric TP/FP claim. Comparison B is reported so a reader can check whether any gap in A is just a class effect.
