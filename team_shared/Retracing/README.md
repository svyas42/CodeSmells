# Person A shared pack

Two audiences, two files.

| Give this to | File |
|---|---|
| **Prof. Xu (16 Sep)** | `Sep16_Consultant_Briefing.md` |
| **Teammates B, C, D** | this README + the two CSVs below |

Paths in the CSVs are relative to the **repo root**.

## Teammate files

| File | What |
|---|---|
| `teammate_warning_subset.csv` | Evaluation set: **11 hallucination** + **22 Sound controls** (11 TP, 11 FP). |
| `all_24_misclassifications.csv` | All 24 author-`Not sound` rows with our §4.5.4 buckets. |

How to use `teammate_warning_subset.csv`:

- `subset == hallucination` — cases self-consistency / self-validation should try to catch.
- `subset == control` — no-regression: do not flip a correct TP/FP.
- Open `classification_result_path` and `prompt_history_path` for the rationale and tool trace.
- `self_validation_can_help == yes` only on hallucination rows.

Do **not** use `evaluation_results/new_experiment_results.csv` for labels. Soundness columns there are empty. Labels come from the original `evaluation_results/evaluation_results.csv`.
