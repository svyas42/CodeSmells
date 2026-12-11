# team_shared

Shared, teammate-facing work products for the CodeCureAgent trustworthiness project
(TAI4SE). Each subfolder is one person's workstream; see that folder's own `README.md` for
how to use its files.

| Folder | Owner | Workstream |
|---|---|---|
| [`Retracing/`](./Retracing/) | Person A | Zero-cost reproduction of the paper's numbers; 11 hallucination + 22 control warning subset with full trace-file provenance. |
| [`faithfulness_rubric/`](./faithfulness_rubric/) | Person C | D1/D2/D3 explanation-faithfulness scoring rubric, scored across all 24 misclassifications + 22 sound controls; see `RQ3_WRITEUP.md`. |
| [`self_validation/`](./self_validation/) | Person D | Self-critique and blind re-derivation mechanisms, live-tested on all 33 warnings; final recommendation in `self_validation/FINAL_RECOMMENDATION.md`. |
| [`API_KEY_SETUP.md`](./API_KEY_SETUP.md) | — | Restrictions/limits to apply when creating the shared OpenAI API key, before anyone runs a live call. |

`warning_classification_robustness/` (Person B — self-consistency across repeats/paraphrases)
lives under `code_cure_agent/` rather than here; see its own `Readme.md`.
