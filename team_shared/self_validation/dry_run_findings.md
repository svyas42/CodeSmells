# Self-critique re-check — findings

## Live results (real data, all 33 warnings, `gpt-4.1-mini-2025-04-14`, temp 0)

**0/11 (0%) hallucinations corrected. 0/22 (0%) controls regressed. All 33 decisions came
back `KEEP` — the mechanism never once flipped or abstained, including on cases with a
directly quotable self-contradiction.**

Full data: `live_run_results.csv`. Reproducible: `python3 self_critique.py --mode live --id <id>`
for any of the 33 IDs in `team_shared/Retracing/teammate_warning_subset.csv`.

**A real bug was found and fixed mid-experiment.** The first implementation of
`build_live_prompt()` passed only the warning's `*_classification_result` (the agent's own
Q1-Q3 paraphrase of what it found) and never read the much larger `*_prompt_history` file,
which contains the actual rule documentation and quoted code the agent fetched via tool
calls. Under that buggy version, 1/11 hallucinations (instance 22) correctly flipped — the
self-critique call reasoned from general domain knowledge about the rule rather than from
any evidence in-context. After fixing `live_run`/`build_live_prompt` to include the real
`prompt_history` content, **instance 22 reverted to `KEEP`**, and the final clean result
across all 33 is 0/11 corrected, 0/22 regressed. This rules out "the model didn't have the
evidence" as the explanation for the null result — it had the real quoted code and the real
rule documentation for every case, including instance 262, where the model was shown the
exact code the paper's authors say the agent hallucinated "proper indentation" about, and
still endorsed the hallucinated claim as "fully supported by the provided code snippet."

**Reading the rationale text across all 33 rows, a consistent pattern emerges:** every
`KEEP` rationale restates the original agent's own claims as if evaluating them, without
actually re-deriving the underlying fact (regex semantics, Java reference semantics, visual
indentation, boundary-condition logic) independently. The self-critique call behaves less
like an independent verifier and more like a second pass of the same reasoning that produced
the original verdict — it does not disagree with itself even when given the exact material
needed to. This matches a known limitation discussed in the LLM self-correction literature:
models asked to critique their own prior output post-hoc tend to confirm it rather than
revise it, even when the correct answer is derivable from the same context (sometimes called
self-correction/confirmation bias). We have not independently verified a specific citation
for this project — flagging it as the working hypothesis for Prof. Xu, not an established
fact.

**What this means for the mechanism as designed:** a post-hoc self-critique call, shown its
own prior verdict and asked to check for contradictions, is very safe (0% regression — it
never damages a correct verdict) but, on this evidence, not effective at correcting
hallucinations (0% catch rate). The mechanism needs to be redesigned, not just re-prompted,
before it's worth wiring into `give_final_verdict`. See "Recommended pivot" below.

### Pivot: blind re-derivation instead of post-hoc critique

Rather than showing the critique call the original verdict and asking it to find fault with
it, have it answer Q1-Q3 **independently, without ever seeing the first verdict or reason**,
using the same evidence (extracted leak-free via `extract_raw_evidence()`, which keeps only
real tool-call results and strips the agent's own Q&A conclusions — verified by manual
inspection to carry zero trace of the original verdict). Then mechanically compare the two
independent verdicts:

- **Agree** → keep (fast, cheap).
- **Disagree** → flag for a third, tie-breaking call or human review, rather than trusting
  either verdict blindly.

This is a different mechanism from Person B's self-consistency (repeating the *same*
prompt/temperature multiple times) — it deliberately withholds the first verdict from the
second call, which is the one change the self-correction literature suggests actually helps.
It costs one more full classification-style call per warning than the critique approach.

**Result (v1 prompt, live, all 33 warnings): removes the anchoring problem, but trades it
for a new one.**

| Metric | Result |
|---|---|
| Hallucination catch rate | **9 / 11 (81.8%)** corrected (22, 62, 178, 201, 202, 262, 268, 285, 286) |
| Still wrong | 2 / 11 (138, 141) — genuine model knowledge gaps (Java casting / `Arrays.asList`
semantics), not anchoring artifacts |
| Control-set regression rate | **12 / 22 (54.5%)** — far above the 0% guardrail |

So removing the anchor works — the model will now disagree with a prior verdict when given
the chance — but it over-corrects. 10 of the 12 regressions are in the same direction
(FP → wrongly re-verdicted TP); only 2 are TP → wrongly FP and look like unrelated factual
errors, not the same bias. Root cause, diagnosed by reading all 12 broken controls' reasoning
text: the canonical Question 3 wording ("if there is some way to fix the violation, fixing
should be preferred") is near-tautologically true for almost any code, so answering it
without weighing the *specific* reason Question 2 gave for the code being intentional tips
the verdict toward "should fix." Instance 105 shows this as a literal self-contradiction —
its own reasoning says "intentional and necessary... though a fix might be possible," yet it
still verdicts TP.

**Attempted fix (v2 prompt): add a "Question 2.5" step** forcing the model to state the
specific intentional reason from Q2 before Q3, then requiring Q3 to judge fixability
*against that specific reason* rather than in the abstract — with "best practice" /
"readability" / "convention" explicitly ruled out as sufficient grounds to override
intentionality (only a concrete correctness/security/functional defect can).

**Now live-tested across the full 33-warning set** (originally only the 9 confirmed v1
regressions + 2 hallucination spot-checks; the remaining 22 — including 2 more true v1
regressions that weren't in the original 9, and instance 176, which had errored outright
under v1 and so was never classified as a regression at all — were run Nov 14).

| Metric | v1 | v2 (full 33) |
|---|---|---|
| Hallucination catch rate | 9/11 (81.8%) | **8/11 (72.7%)** |
| Control-set regression rate | 12/22 (54.5%) | **8/22 (36.4%)** |

v2 is a real regression-rate improvement but **not a strict win** — it trades which errors
it fixes rather than dominating v1 on both axes:

- **4 of v1's 12 regressions are fixed under v2**: instances 2, 10, 105 (the 3/9 already
  reported from the partial spot-check) **plus instance 176**, newly resolved now that it
  can be tested at all (v1 never produced a real verdict for it to begin with).
- **8 of v1's 12 regressions are completely unaffected by v2** (7, 16, 21, 23, 52, 79, 168,
  204) — identical verdict and, for most, near-identical reasoning text under both versions.
  Of these, 23 and 168 confirm the hypothesis already raised above: they're the 2
  TP→wrongly-FP regressions that look like unrelated factual errors rather than the
  FP→wrongly-TP intentionality-override pattern Question 2.5 specifically targets, so it
  makes sense the fix doesn't touch them. The other 6 (7, 16, 21, 52, 79, 204) are the
  pattern Question 2.5 *was* designed for, and it still doesn't fix them — see the three
  sub-failure-modes below, all still observed under v2 exactly as described.
- **On the hallucination side, v2 is a net loss of one catch, not neutral.** The original
  partial test only spot-checked 22 and 286 (both held). The full run shows v2 newly catches
  **141** (wrong under v1, fixed under v2 — the array/varargs reasoning now goes through
  correctly) but **loses 178 and 285**, both of which v1 caught and v2 now gets wrong again.
  This was not visible from the 2-instance spot-check and is a new finding: the Question 2.5
  change has side effects on the hallucination set, not just on controls.

The three sub-failure-modes identified from the partial run hold up unchanged against the
full data:

1. **Security/correctness escape valve invoked too broadly** (7, 16, 21) — unaffected by v2.
2. **Calibration instruction sometimes ignored outright** (52, 79) — unaffected by v2.
3. **Question 2 fails to identify the intentional reason in the first place** (204), so
   Question 2.5 never activates — unaffected by v2.

**Status for the proposal (updated): the full 33-warning run confirms v2 is a partial,
asymmetric improvement, not a resolved mechanism.** It cuts the regression rate nearly in
half (55%→36%) but does so while slightly reducing the catch rate (82%→73%), and 8 of the
original 12 regressions — the exact cases the fix was aimed at in 6 of the 8 — are entirely
unmoved. A final mechanism recommendation (ship v2 as-is with these caveats named
explicitly, attempt a v3 targeting the three sub-failure-modes individually, or gate on
verdict-direction only and treat the rest as future work) should be made against this full
picture, not the partial one.

---

# Self-critique re-check — dry-run findings (superseded by live results above)

The section below is the pre-registered *projection* that motivated running the live
experiment. It is kept for the record because it was written and locked before any live
call was made (see git history), which is what makes the null result above meaningful rather
than a foregone conclusion.

Generated by `python3 self_critique.py` (dry-run mode, zero API cost) against the
33-warning evaluation set. Full row-by-row output: `dry_run_results.csv`. Reproducible —
rerun the script to regenerate.

## Headline numbers

| Metric | Result |
|---|---|
| Hallucination catch rate | **10 / 11 (90.9%)** corrected to the true label |
| Abstained (flagged, not corrected) | 1 / 11 — instance 285 |
| Control-set regression rate | **0 / 22 (0.0%)** |

These are **projections**, not live-model results: each row is a manual determination of
what the self-critique prompt would find, made by re-reading the warning's own saved
`*_classification_result` (and, for two instances, cross-checked against
`team_shared/faithfulness_rubric/pilot_scores.csv`), not a call to the API. The mechanism and
metric were fully locked (`DESIGN.md`, `self_critique_prompt_template.md`) before this
analysis was done, so this is not a post-hoc fit to a chosen target.

## What the dry run shows

**6 of 11 hallucination cases are high-confidence catches** — the contradiction is
quotable directly from material already in that warning's own trace, no new information
needed:

| ID | Project / Rule | Contradiction |
|---|---|---|
| 141 | protostuff / S3878 | Reads `Arrays.asList(...)` then claims it's not the varargs method |
| 262 | Vitro / S3973 | Claims "proper indentation" on the exact code quoted as missing it |
| 286 | geometry-api-java / S1226 | States reassignment doesn't propagate to the caller, then still argues it must be preserved as an "output parameter" |
|