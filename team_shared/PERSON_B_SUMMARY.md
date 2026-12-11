# Person B: Self-Consistency (Repeats + Paraphrase): Work Summary

**Owner:** Richa Jha 
**Folder:** 

This document lists every Person B task from `team_shared/REMAINING_TASKS.md`, what was done for each, how, why, and what we found.

---

## Starting point

Before this work, Person B had only a proposal-stage demo (`self_consistency_demo.py`) using made-up verdicts. On Nov 2, Sameeksha (Person D) added `self_consistency_live.py` (live Experiment 1 code, smoke-tested on one call for warning 22) and a first draft of `motivating_example_warning_22.md`, leaving the full run to Person B.

**Shared method for all experiments.** Each warning's original trace (`prompt_history`) contains the exact final message the agent saw right before giving its verdict: the code it read, the rule documentation, and its own answers to Q1-Q3. We resend that message to the same model the agent used (`gpt-4.1-mini-2025-04-14`) at the same temperature (0). This tests the stability of the **final decision given fixed, already-gathered context**, not a full rerun of the agent.

**Evaluation set** (`team_shared/Retracing/teammate_warning_subset.csv`), 33 warnings:

| Group | Agent said | Truth | IDs |
|---|---|---|---|
| Hallucination | FP | TP | 22, 62, 138, 141, 178, 201, 202, 262, 268, 285, 286 |
| Sound-FP | FP | FP | 2, 7, 10, 16, 21, 52, 77, 79, 105, 176, 204 |
| Sound-TP | TP | TP | 1, 8, 9, 23, 28, 51, 72, 76, 101, 168, 203 |

---

## Task 1: Run Experiment 1 live (5 repeats x 33 warnings = 165 calls)

**Status:** Done

**What:** Each of the 33 final prompts was sent unchanged 5 times. For each warning we recorded all 5 verdicts, the majority verdict and the agreement rate (share of calls matching the majority).

**How:** `python self_consistency_live.py --mode live --all --repeats 5`, using Sameeksha's script as-is. Its settings were checked first: the original agent's temperature is 0 (`agent_core/config/config.py`), so the replay matches it. An API key was created in the course OpenAI project (TAI4SE-Static Analysis Warning Classification Project) and stored in a git-ignored `.env` via `set_api_key.py`.

**Why:** To test whether wrong verdicts are "wobbly", i.e. whether asking the same question again gives a different answer more often for hallucinations than for correct verdicts.

**Results** (`self_consistency_results.csv`):

| Group | Mean agreement | Warnings with any disagreement |
|---|---|---|
| Hallucination | 100% | 0 / 11 |
| Sound-FP | 98.2% | 1 / 11 (#105: FP x4, TP x1) |
| Sound-TP | 100% | 0 / 11 |

- 32 of 33 warnings gave the same verdict 5 out of 5 times.
- All 11 hallucinations repeated the same wrong FP every time.
- **Warning #21** (sound-FP): the original agent said FP (correct), but all 5 replays said TP. Same prompt, different verdict from the original session.

---

## Task 2: Build the paraphrased Q1-Q3 variants

**Status:** Done (LLM-drafted, manually checked by Richa)

**What:** Two reworded versions of the agent's three classification questions, keeping their meaning:
- **v1_lexical:** synonym substitution, same sentence structure (e.g. "correctly raised" -> "properly reported").
- **v2_restructure:** clauses reordered, active/passive voice switched (e.g. Q3 starts with "Without breaking important functionality, ...").

**How:**
1. Extracted the exact original wording of Q1-Q3 from the prompts and confirmed it appears word-for-word in the final prompts (all 33, except #202 which only reached Q1 and #77 which only reached Q2).
2. Claude drafted both variants (`paraphrase_variants.json`).
3. Richa compared each against the original using the criteria checklist in `PARAPHRASE_CHECK.md` and made two changes:
   - v1 Q3: "significant functionality" changed back to **"important functionality"**, because "significant" could read as a higher bar for "cannot be fixed", nudging the agent toward TP.
   - v2 Q3: "there may still be a way to fix the violation; is there?" replaced with the neutral **"could the violation perhaps still be fixed?"**, because the draft asserted a fix may exist, a possible hint toward TP.
4. A zero-cost dry run confirmed the swap works on all 66 prompts (33 warnings x 2 variants).

**Why:** This follows the strategy already committed to in the deck (two paraphrase axes, LLM-drafted then manually checked) so that Experiment 2 changes only the wording, not the TP/FP decision criteria.

---

## Task 3: Run Experiment 2 live (paraphrased questions)

**Status:** Done (198 calls)

**What:** The same 33 final prompts with only the Q1-Q3 wording swapped for each paraphrase, 3 calls per variant. Each paraphrased majority verdict was compared with the Experiment 1 (original-wording) majority.

**How:** New script `paraphrase_live.py`, which reuses Experiment 1's prompt extraction and response parsing and only replaces the question text. Run with `python paraphrase_live.py --mode live --all --repeats 3`. Results in `paraphrase_results.csv`.

**Why:** To test whether the agent's verdict depends on how the questions are worded. Because Experiment 1 showed almost no run-to-run variation, any flip here can be attributed to wording rather than noise.

**Results:**
- All 11 hallucinations stayed FP under both paraphrases (rewording did not correct any of them).
- All sound-TP verdicts unchanged; 10 of 11 sound-FP unchanged.
- **Warning #21** again split: v1 gave FP, FP, TP (majority FP, now matching the truth); v2 gave TP, FP, TP (majority TP).

---

## Task 4: Implement the revised RQ2 design (agreed with Bowen)

**Status:** Done

**What:** Agreement rate per group (hallucination, sound-FP, sound-TP) and two comparisons:
- **A. Hallucination vs. sound-FP:** both predicted FP, so this asks whether *wrong* verdicts are less consistent.
- **B. Sound-TP vs. sound-FP:** both correct, so this asks whether consistency differs by *predicted class* alone.

**How:** New script `rq2_analysis.py` (no extra libraries needed), which writes `rq2_results.md`. It uses an exact two-sided permutation test on mean agreement and Fisher's exact test on the number of unstable warnings, both suitable for n = 11 per group. It also reports Experiment 2 flip rates, combined stability across all 11 calls per warning, and each warning's recorded Q3 answer. The statistics were checked against standard reference values before use.

**Why:** Comparison A alone could mix up "wrong" with "predicted FP". Comparison B separates the two: a gap in A without a gap in B would support consistency as an error signal.

**Results:**

| Comparison | Agreement | Permutation p | Fisher p |
|---|---|---|---|
| A: Hallucination vs. sound-FP | 100% vs. 98.2% | 1.000 | 1.000 |
| B: Sound-TP vs. sound-FP | 100% vs. 98.2% | 1.000 | 1.000 |

All 363 calls combined: hallucination 121/121 FP; sound-TP 121/121 TP; sound-FP 112 FP / 9 TP, with all 9 TPs from #21 (8 of 11) and #105 (1 of 11).

**Key finding, explaining the result:** the verdict follows the agent's own earlier Q3 answer ("can it be fixed without breaking important functionality?"):

| Group | Q3 answered "No" | Q3 answered "Yes" | Other / not reached |
|---|---|---|---|
| Hallucination | 10 | 0 | 1 |
| Sound-FP | 8 | 1 | 2 |
| Sound-TP | 0 | 11 | 0 |

Once the agent has said "No, it can't be fixed", FP is the only consistent verdict, so re-asking the final question reproduces it. The hallucination happens earlier, during evidence gathering and Q1-Q3 answering.

**Conclusion:** Self-consistency at the final decision step does **not** flag this agent's hallucinations. It is consistently wrong, not randomly wrong.

Full write-up: `RQ2_WRITEUP.md`.

---

## Task 5: Write the "careful conclusion" caveat

**Status:** Done (in `RQ2_WRITEUP.md`, section "Scope and limitations", and generated into `rq2_results.md`)

**What:** All 11 known hallucinations are FP-direction (the agent dismissed a real issue); there are no TP-direction hallucinations. So the finding is stated only for false-FP errors, with no symmetric TP/FP claim.

**How / why:** The caveat was originally written before the results were known. Once the result turned out to be a null finding, it was reworded so it holds whatever Comparison A shows: the absence of a consistency signal is also established only for FP-direction errors. Three other limitations were added:
- Only the final decision step was tested, not a full agent rerun.
- n = 11 per group gives low statistical power ("no evidence of a difference", not "proof of no difference").
- One model at temperature 0.

---

## Task 6: Build the warning #22 motivating-example slide/section

**Status:** Section and slide content done; **slide still to be added to the final deck**

**What:** `motivating_example_warning_22.md` was updated with our real numbers, a slide layout (title, two columns, takeaway line) and about 30 seconds of speaker notes.

**What changed from the original task wording, and why:** The task described #22 as "same warning, same prompt, different verdict across runs". Our data showed the opposite for the same prompt:

| Run | Verdict |
|---|---|
| Original agent | FP (wrong) |
| Paper authors' full rerun | correct (TP) |
| Our replays of the final decision (5 identical + 6 paraphrased) | FP in 11 of 11 |

The verdict changed only when the **whole agent** was rerun, including evidence gathering. In the original trace the agent had already answered Q3 "cannot be fixed without breaking important functionality", which locks in FP. So the slide was reframed as: *a full rerun flips; re-asking the final question doesn't, so the instability is upstream.* This is accurate and ties the example directly to the RQ2 result. The task text in `REMAINING_TASKS.md` was updated to match.

---

## Files

| File | New / changed | Purpose |
|---|---|---|
| `self_consistency_results.csv` | changed | Experiment 1 results (33 rows) |
| `paraphrase_variants.json` | new | Original + two paraphrased Q1-Q3 versions |
| `PARAPHRASE_CHECK.md` | new | Manual review checklist and Richa's decisions |
| `paraphrase_live.py` | new | Experiment 2 runner |
| `paraphrase_results.csv` | new | Experiment 2 results (66 rows) |
| `rq2_analysis.py` | new | RQ2 statistics and tables |
| `rq2_results.md` | new (generated) | RQ2 tables, regenerated by the script |
| `RQ2_WRITEUP.md` | new | Report-ready RQ2 section with caveat |
| `motivating_example_warning_22.md` | changed | Real numbers, slide text, speaker notes |
| `Readme.md` | changed | Documents all of the above |
| `PERSON_B_SUMMARY.md` | new | This file |

**Reproduce everything** (from this folder, with `.venv` active and `OPENAI_API_KEY` set):

```bash
python self_consistency_live.py --mode live --all --repeats 5    # Experiment 1: 165 calls
python paraphrase_live.py --mode live --all --repeats 3          # Experiment 2: 198 calls
python rq2_analysis.py                                            # writes rq2_results.md
```

## Open item

- Add the warning #22 slide to the team's final deck (content ready in `motivating_example_warning_22.md`).
