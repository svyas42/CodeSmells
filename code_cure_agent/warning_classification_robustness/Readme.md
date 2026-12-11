# Warning Classification Robustness

## Goal

This part of the project investigates the robustness of CodeCureAgent's
warning classification.

The main research question is:

**Are incorrect or hallucination-related classifications less stable than
correct classifications across repeated runs and small changes in prompt
wording?**

CodeCureAgent classifies static-analysis warnings as either:

- TP (True Positive): the warning should be fixed
- FP (False Positive): the warning should be suppressed/not fixed

A trustworthy classifier should ideally produce stable decisions when the
underlying warning has not changed.

---

## Evaluation Set

For the proposed experiment, we selected 33 warnings from the reconstructed
CodeCureAgent evaluation results.

The set contains:

- 11 hallucination/misclassification cases
- 11 correctly classified TP controls
- 11 correctly classified FP controls

The hallucination/misclassification warning IDs are:

22, 62, 138, 141, 178, 201, 202, 262, 268, 285, 286

The TP control warning IDs are:

1, 23, 51, 72, 101, 168, 203, 9, 28, 8, 76

The FP control warning IDs are:

2, 77, 10, 21, 52, 79, 105, 176, 204, 7, 16

The control groups allow us to compare unstable or incorrect cases with
warnings that CodeCureAgent originally classified correctly.

---

## Experiment 1 - Repeated Classification

Each warning will be classified multiple times using the same original
CodeCureAgent classification prompt.

For the full experiment, we plan to perform five repeated classifications
per warning.

Example:

Run 1 -> TP
Run 2 -> TP
Run 3 -> FP
Run 4 -> TP
Run 5 -> TP

The majority verdict in this example is TP.

The agreement rate is:

4 / 5 = 80%

A higher agreement rate means that the classifier is more stable across
repeated runs.

We will compare agreement rates across:

1. Hallucination/misclassification cases
2. Correct TP controls
3. Correct FP controls

### Hypothesis

Hallucination-related misclassifications may show lower agreement across
repeated classifications than correctly classified warnings.

If this pattern exists, self-consistency could potentially be used as a
simple warning signal for unreliable classifications.

---

## Experiment 2 - Prompt Paraphrase Sensitivity

The second experiment will test whether small changes in prompt wording
change CodeCureAgent's TP/FP decision.

We will create semantically equivalent versions of the classification
questions while preserving the original meaning and TP/FP decision criteria.

The following will remain unchanged:

- Warning
- Source code
- SonarQube rule
- Classification task
- Model and other experimental settings

Only the wording of the classification prompt will change.

We will then compare the resulting verdicts with the verdict obtained using
the original prompt.

This measures whether CodeCureAgent is sensitive to small changes in how the
same classification question is expressed.

---

## Metrics

For each warning, we plan to record:

- Original TP/FP verdict
- Repeated TP/FP verdicts
- Majority verdict
- Agreement rate
- Whether the majority verdict matches the ground truth
- Whether the verdict changes after prompt paraphrasing

The primary comparison will be the agreement rate between hallucination
cases and correctly classified controls.

---

## Proposal-Stage Demo

For the proposal stage, we implemented the self-consistency calculation
locally without making model API calls.

The demonstration uses illustrative verdicts:

TP, TP, FP, TP, TP

The majority verdict is TP and the agreement rate is 80%.

These illustrative verdicts are NOT reported as experimental results.

The demo verifies the calculation that will later be applied to the actual
CodeCureAgent outputs.

The full repeated and paraphrased CodeCureAgent experiments will be
performed during the implementation stage when the required model API
access is available.

---

## Implementation Stage: Experiment 1 (live)

`self_consistency_live.py` is the real, live-call implementation of
Experiment 1 (supersedes the demo above for actual results). For each
warning it extracts the *exact* final-turn prompt from the warning's real
`prompt_history` (the same evidence, rule doc, code, and already-answered
Q1-Q3 the original agent had, verified to be the agent's literal final USER
message before it decided) and resends it verbatim to
`gpt-4.1-mini-2025-04-14` at temperature 0, N times, recording whether it
calls `give_final_verdict` (and with which TP/FP) or chooses a different
command instead (logged as `OTHER:<command_name>` — a repeat abandoning the
decision entirely is itself a self-consistency result).

Status as of this commit: infrastructure built and smoke-tested live on
warning 22 (1 repeat, reproduced the original FP — see
`motivating_example_warning_22.md`). **The full run (33 warnings x 5 repeats
= 165 calls, ~$0.25-0.30 at current pricing, within the ~$2-3 already
budgeted for this experiment per `team_shared/API_KEY_SETUP.md`) has not
been run yet** — holding off so Person B can decide when/whether to kick off
the full batch rather than having it run without her.

```
python3 self_consistency_live.py --mode dry_run --id 22            # zero-cost sanity check
python3 self_consistency_live.py --mode live --id 22 --repeats 5   # one warning
python3 self_consistency_live.py --mode live --all --repeats 5     # full 33-warning set
```

Results land in `self_consistency_results.csv`, keyed by `instanceID` so
re-running an ID updates its row instead of duplicating it.

---

## Implementation Stage: Experiment 2 (live) + RQ2 analysis

`paraphrase_live.py` resends the same final-turn prompt as Experiment 1 with only the wording
of Q1-Q3 replaced by a paraphrase from `paraphrase_variants.json`. The agent's recorded
answers and all gathered context stay identical, so this measures sensitivity of the final
decision to question wording. Dry-run verified on all 33 warnings x 2 variants (202 and 77
reached their final step before answering all questions; only the questions present are
swapped).

```
python3 paraphrase_live.py --mode dry_run --all                 # zero cost
python3 paraphrase_live.py --mode live --all --repeats 3        # 198 calls
python3 rq2_analysis.py                                         # writes rq2_results.md
```

Run order: Experiment 1 full batch -> complete PARAPHRASE_CHECK.md -> Experiment 2 ->
rq2_analysis.py.

---

## Files

### `pilot_results.csv`

Contains the 33-warning evaluation set and placeholders for repeated and
paraphrased classification results.

### `self_consistency_demo.py`

Implements a simple demonstration of majority-vote and agreement-rate
calculation on illustrative (non-real) data. Proposal-stage only.

### `self_consistency_live.py`

Real, live implementation of Experiment 1 (repeated classification) against
the actual CodeCureAgent traces. See "Implementation Stage" above.

### `self_consistency_results.csv`

Live results from `self_consistency_live.py`, keyed by `instanceID`.

### `paraphrase_variants.json` / `PARAPHRASE_CHECK.md`

Experiment 2 question paraphrases (v1_lexical: synonym substitution; v2_restructure:
clause order / voice) and the manual checklist confirming each keeps the original TP/FP
decision criteria. Variants are LLM-drafted; the checklist must be completed before the live run.

### `paraphrase_live.py`

Experiment 2 runner. Same final-turn replay as Experiment 1, with only the Q1-Q3 wording
swapped. Results go to `paraphrase_results.csv` (one row per warning x variant).

### `rq2_analysis.py` -> `rq2_results.md`

Revised RQ2 analysis: agreement rate for hallucination / sound-FP / sound-TP groups,
Comparison A (hallucination vs sound-FP) and Comparison B (sound-TP vs sound-FP) with exact
permutation and Fisher tests, Experiment 2 flip rates, warning #22 numbers, and the scoped
"careful conclusion" caveat.

### `RQ2_WRITEUP.md`

Report-ready RQ2 section: design, results of both experiments, interpretation (the verdict
follows the agent's own earlier Q3 answer, so hallucinations are fixed upstream of the decision
step), and the scoped careful-conclusion caveat.

### `motivating_example_warning_22.md`

The concrete, citable self-consistency motivating example requested by the
professor after the proposal presentation (warning #22: original run
hallucinated FP on a real concurrency bug; paper authors note a rerun
classified it correctly).

### `Readme.md`

Documents the warning-classification robustness experiment.