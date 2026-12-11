# Self-validation (Person D)

Design + zero-cost dry run for the self-critique re-check mechanism, evaluated against the
11 hallucination + 22 control warnings identified in `team_shared/Retracing/`.

**Read in this order:**

1. [`DESIGN.md`](./DESIGN.md) — which failure modes this mechanism targets, the exact
   `give_final_verdict` hook point in the codebase, why self-critique was chosen over
   majority-vote / confidence-gating, and the locked catch-rate / regression-rate metric.
2. [`self_critique_prompt_template.md`](./self_critique_prompt_template.md) — the actual
   prompt, with rationale for each design choice in the wording.
3. [`self_critique.py`](./self_critique.py) — runnable implementation. `dry_run` mode (the
   default) costs nothing and uses hand-verified projections grounded in each warning's own
   saved trace; `live` mode calls `gpt-4.1-mini-2025-04-14` once the API key exists
   (`team_shared/API_KEY_SETUP.md`) and refuses to run instead of silently falling back if
   the key is missing.
4. [`dry_run_results.csv`](./dry_run_results.csv) — the 33-row output of
   `python3 self_critique.py`.
5. [`dry_run_findings.md`](./dry_run_findings.md) — **read this one first.** Live results
   (real `gpt-4.1-mini` calls on all 33 warnings) are at the top: 0/11 (0%) hallucinations
   corrected, 0/22 (0%) controls regressed — the mechanism never disagreed with the prior
   verdict. The original dry-run projection (10/11, 90.9%) that motivated running the live
   experiment is kept below it for the record. A recommended pivot (blind re-derivation
   instead of post-hoc critique) is proposed but not yet implemented.
6. [`live_run_results.csv`](./live_run_results.csv) — the raw per-warning live output
   (decision + rationale) behind that finding.

**To reproduce:** `python3 self_critique.py` from this folder (dry-run, default, free) or
`python3 self_critique.py --mode live --id <id>` (real call, needs `OPENAI_API_KEY` — see
`team_shared/API_KEY_SETUP.md`). Live results upsert into `live_run_results.csv` by
instance ID, so re-running one ID doesn't erase the others.

**Status:** design + prompt + code + dry-run projection + full live validation (33/33
warnings) all done. Result is a negative one for this specific mechanism — see
`dry_run_findings.md` for what we recommend trying next.
