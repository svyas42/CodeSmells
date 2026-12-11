# RQ2: Is self-consistency a signal of hallucinated classifications?

*Person B (Richa Jha). Data: `self_consistency_results.csv`, `paraphrase_results.csv`. Tables regenerate with `python3 rq2_analysis.py` -> `rq2_results.md`.*

## Question and design

RQ2 asks whether CodeCureAgent is less self-consistent on the warnings it gets wrong. Following the revised design agreed with Bowen, we compare three groups of 11 warnings each:

| Group | Agent verdict | Ground truth |
|---|---|---|
| Hallucination | FP | TP |
| Sound-FP control | FP | FP |
| Sound-TP control | TP | TP |

Two comparisons isolate the two things that could drive a difference:

- **A. Hallucination vs. sound-FP.** Both groups were predicted FP, so this holds the predicted class fixed and asks whether *wrong* verdicts are less consistent.
- **B. Sound-TP vs. sound-FP.** Both groups are correct, so this holds correctness fixed and asks whether consistency differs by *predicted class* alone.

**Method.** For each warning we replayed the exact final-turn prompt the original agent saw before deciding (same code, rule documentation and its own recorded answers to Q1-Q3) to `gpt-4.1-mini-2025-04-14` at temperature 0, the agent's own setting. Experiment 1 sent it unchanged 5 times (165 calls). Experiment 2 replaced only the wording of Q1-Q3 with two manually checked paraphrases, one lexical and one restructured, 3 times each (198 calls). That is 11 calls per warning, 363 in total. This measures the stability of the **final decision given fixed, already-gathered context**, not of the full agent pipeline.

## Results

**Experiment 1 (5 identical repeats)**

| Group | Mean agreement | Warnings with any disagreement |
|---|---|---|
| Hallucination | 100% | 0 / 11 |
| Sound-FP | 98.2% | 1 / 11 (#105: 4 FP, 1 TP) |
| Sound-TP | 100% | 0 / 11 |

- Comparison A: 100% vs. 98.2%; exact permutation test p = 1.000; Fisher's exact test on unstable counts p = 1.000.
- Comparison B: 100% vs. 98.2%; p = 1.000 on both tests.

**Experiment 2 (paraphrased questions).** No hallucination or sound-TP verdict changed under either paraphrase. Of the 66 warning-variant pairs, one majority verdict changed relative to Experiment 1: warning #21 (sound-FP) under the lexical paraphrase.

**All 363 calls combined.** Hallucination: 121/121 FP. Sound-TP: 121/121 TP. Sound-FP: 112 FP, 9 TP, and all 9 TPs come from two warnings, #21 (8 of 11 TP) and #105 (1 of 11 TP).

## Interpretation

**Self-consistency at the decision step does not flag this agent's hallucinations.** On all 11 hallucination cases, the agent gave the same wrong FP verdict on every one of 121 calls, under repetition and under rewording. The hallucination group was, if anything, slightly *more* stable than the correct sound-FP group. So in this setup, low consistency does not predict a wrong verdict (Comparison A), and consistency does not differ meaningfully by predicted class either (Comparison B).

**Why: the error is fixed before the decision step.** The agent answers Q3 ("can the violation be fixed without breaking important functionality?") before giving its verdict, and that answer is part of the context every replay sees. In 10 of the 11 hallucinations, the recorded Q3 answer is already "No, it cannot be fixed" (the 11th, #202, decided before reaching Q3). Every sound-TP warning answered Q3 "Yes". Given its own earlier answer that a fix would break functionality, FP is the coherent verdict, and the model reproduces it reliably. The hallucination lives in the earlier evidence-gathering and question-answering steps, not in the final verdict. This is consistent with warning #22 (see `motivating_example_warning_22.md`): the paper authors report that a full rerun of the agent got it right, while our fixed-context replays never flipped.

**Where instability does appear.** The only unstable warnings are two correct FP controls, #21 and #105. Both are cases where the agent judged that the rule applies (Q1: yes) but that the code cannot be fixed (Q3: no). For #21, the replays mostly disagree with the original agent's correct FP. Five hallucinations share the same Q1-yes / Q3-no pattern and are fully stable, so this pattern alone does not explain the instability.

## Scope and limitations (careful conclusion)

- **One error direction only.** All 11 known hallucinations are FP-direction: the agent dismissed a real issue. There are no TP-direction hallucinations in the set. Our finding that self-consistency does not flag hallucinations is therefore established only for false-FP errors. It does not show that consistency would fail, or succeed, on wrong TP verdicts, and we make no symmetric TP/FP claim.
- **Decision step only.** We hold the gathered context fixed. A full rerun of the agent, including evidence gathering, may well be less consistent (as warning #22 suggests); we did not measure that.
- **Small sample.** With n = 11 per group, the tests have low power. The null result means "no evidence of a difference at this sample size", not proof of no difference. That said, a perfect 121/121 on the hallucination group leaves no hint of a trend in the hypothesised direction.
- **Single model and temperature.** gpt-4.1-mini at temperature 0, matching the original agent. Higher temperatures could produce more variation.

## Implication

Re-asking the final question, or rewording it, is not a useful hallucination detector for this agent. A consistency check would have to resample earlier in the pipeline, at the evidence-gathering and Q1-Q3 answering steps, where the errors originate.
