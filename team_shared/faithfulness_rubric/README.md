# Faithfulness Rubric

Draft rubric for scoring whether a CodeCureAgent classification-sub-agent trace is
*faithful* to (a) the SonarQube rule documentation it fetched and (b) the paper's
ground-truth manual-inspection labels — as opposed to merely *correct*. See
`rubric.md` §1 for why those are scored separately.

| File | What |
|---|---|
| `rubric.md` | The rubric itself: three scoring dimensions (D1 rule-text faithfulness, D2 evidence grounding, D3 outcome correctness), how they combine into a composite label, and full worked reasoning for the 3 pilot instances. |
| `pilot_scores.csv` | Machine-readable scores for the pilot (instanceIDs 141, 22, 24), cross-checked against `team_shared/Retracing/all_24_misclassifications.csv`'s existing `error_bucket` column. |
| `misclassification_scores.csv` | Scores for all 24 misclassifications (the 3 pilot rows unchanged, plus 21 scored on 2026-11-08), with the same columns as the pilot plus `decisive_answer`, `borderline`, `secondary_issues` and `scored_in`. |
| `misclassification_scoring.md` | Results write-up for the 24: headline numbers, the 9 disagreements with `error_bucket`, borderline calls, and side findings (a doc-version mismatch in the ground truth for 73, and a `search_for_patterns` tool bug). |
| `RQ3_WRITEUP.md` | Report-ready RQ3 results section (task 5): composite label vs ground truth, D1/D2 by ground truth, agreement with `error_bucket` (15/24 on the misclassifications), how the open calls would change the numbers, and limitations. Every figure cites its source file and column. |
| `bucket_crosscheck.md` | Task 4: composite label vs `error_bucket` on all 46 rows (33-warning subset + the other 13 misclassifications). 37/46 agree; 15/24 on the misclassifications (the controls agree by construction). The 9 disagreements by kind, and the controls whose reasoning is unfaithful although the verdict is right. |
| `d1_stress_test.md` | D1 stress test on the `vague_docs` bucket: whether D1 separates it (alone, no; with D2, 2/6 vs 0/18), the row the scores miss (200), rule docs as fetched (sonar-java 7.16) vs current, and proposed rubric changes (not yet applied). |
| `d1_stress_test.csv` | Claude's draft codes for the stress test (24 misclassifications): the verbatim warning message, `gt_basis`, `doc_sufficiency`, and whether the ground truth's clause is in the received / current doc. The doc-sufficiency codes (`gt_basis`, `doc_sufficiency` and the two clause columns) were not manually checked and are not used. |
| `d1_stress_manual_scoring.csv` | Manually checked version of `d1_stress_test.csv` (2026-11-12), without the unchecked doc-sufficiency columns (removed 2026-11-13). These are the stress-test codes to cite; `d1_stress_test.py` reads this file. |
| `d1_stress_test.py` | `verify` checks `d1_stress_manual_scoring.csv` against the traces and `misclassification_scores.csv`; `tables` recomputes the comparisons in the write-up. |
| `control_scores_manual_scoring.csv` | Manually checked scores for the 22 sound controls. D3 (`Match`) and the composite (`Sound`, per §4) are fixed because every control has `classification_correct = yes`. These are the control scores to cite and to use in analysis (e.g. `d1_stress_test.py`). |
| `control_scores_llm_draft.csv` | **Unverified** LLM-drafted candidate scores for the 22 controls (Claude, 2026-11-09), kept separate so the draft and the verified scores can be compared. Every `decisive_claim_quote` passes `control_scoring_kit.py verify`; the scores themselves still need checking against the traces. `borderline` names the alternative score where the call was close. For TP verdicts the draft treats Q1 and Q3 as decisive (a false Q1 or Q3 would flip a TP; Q2 would not, because Q3's prompt says to fix even intentional violations). §3.1(1) does not spell this out. |
| `control_worksheets/` | One read-only worksheet per control: the flagged warning, the agent's answers and verdict, the rule doc as fetched, and every step of the trace's final block in full (the agent's thoughts, command and tool output), grouped by the answer it leads up to, with trace line numbers. You should not need to open the raw trace. Generated; do not edit by hand. |
| `control_scoring_kit.py` | `worksheets` regenerates `control_worksheets/`. `verify` checks that every `decisive_claim_quote` in a scores CSV appears verbatim in that instance's trace files. It does not score anything. |

After editing `control_scores_manual_scoring.csv`, run
`python3 team_shared/faithfulness_rubric/control_scoring_kit.py verify` from the repo root (it
checks that file by default).
