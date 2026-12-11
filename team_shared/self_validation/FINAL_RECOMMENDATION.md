# Self-Validation — Final Mechanism Recommendation

Person D, decided against the full 33-warning v1/v2 data (`dry_run_findings.md`,
`blind_rederivation_results.csv`). Numbers independently re-verified from the raw CSV before
writing this, not taken on trust from the writeup:

| | v1 | v2 |
|---|---|---|
| Hallucination catch | 9/11 (81.8%) — 22,62,178,201,202,262,268,285,286 | 8/11 (72.7%) — 22,62,**141**,201,202,262,268,286 |
| Control regression | 12/22 (54.5%) | 8/22 (36.4%) |

Both match the reported numbers exactly.

## Decision: do not wire either version as an auto-flipping mechanism

`DESIGN.md` §4 pre-registered the guardrail *before* any live result: regression rate "must
stay at 0, or very close to it, for the mechanism to be worth its extra cost." v1 (54.5%) and
v2 (36.4%) both blow through that by a huge margin — v2 is a real improvement over v1, not a
pass.

**Base-rate argument, not just the guardrail.** This evaluation set is a curated 11
hallucination : 22 control sample, roughly 1:2. The real population isn't that shape: of the
291 manually-inspected warnings, 267 are sound and only 11 are hallucinations (the rest of the
24 not-sound are shallow-context/vague-docs/other, which `DESIGN.md` §1 already says this
mechanism can't address). That's ~24:1 correct-to-hallucination, not 2:1. Applied at that
real ratio, even v2's "improved" 36% regression rate would break far more previously-correct
verdicts than it fixes broken ones — a net accuracy loss, not a gain, despite the healthy-
looking 73-82% catch rate on the balanced evaluation set.

**Why not pursue a v3 instead.** The three remaining failure modes are already diagnosed and
specific (security/correctness escape valve invoked too broadly; calibration instruction
ignored outright; Q2 fails to name the intentional reason so Q2.5 never activates). We already
tried one targeted wording fix (Q2.5) and it traded which errors it catches rather than
shrinking the problem — no strong reason a further prompt tweak closes the gap without new
information the model doesn't have. Combined with the base-rate math above (even a
hypothetical zero-regression version only fixes ~11/291, about 4%, of all sound warnings),
a v3 isn't the highest-value use of remaining time.

## What to recommend instead

`DESIGN.md`'s own original design already names the right fallback, just never acted on it:
"Disagree -> flag for a third, tie-breaking call or human review, rather than trusting either
verdict blindly." Recommend exactly that, scoped down further using what the full data shows:

1. **Never auto-flip.** Treat disagreement between the original verdict and the blind
   re-derivation as a review flag, not an override. A false flag costs a human a second look;
   an auto-flip costs a silently broken correct verdict.
2. **Only run it on FP verdicts.** Every known hallucination and every regression is
   FP-direction. No evidence TP verdicts need this at all, so skip them and halve the cost.
3. Under v2, that flags 8/11 real hallucinations (72.7% recall) for review, at the cost of also
   flagging 8/22 correct FP controls for a human to confirm — workload, not damage.

This is a triage aid for human review, not a drop-in fix for `give_final_verdict`. The
stretch task in `REMAINING_TASKS.md` (wire a mechanism in behind `ENABLE_SELF_VALIDATION=1`)
should not be pursued as an auto-corrector given this; if implemented at all, it should only
ever flag, never override.

**Update:** `review_flagger.py` is this flagging idea as real code (see
`SECOND_RATER_AND_BASE_RATE_FINDINGS.md`). Run on a 25-warning random sample from the
never-verified pool, it flagged 15/25 (60%). There's no ground truth for that sample, so this
isn't a regression rate like the 36.4% above on its own. A manual check of 8 of the 15 flags
found about half were real catches and half were false alarms from the mechanism's own known
over-eager-TP bias -- extrapolated, that puts the practical false-alarm rate at roughly 30% of
the sample, in the same range as the 36.4% control-set figure, not worse.
