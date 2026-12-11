"""
review_flagger.py — prototype of the FINAL_RECOMMENDATION.md mechanism as real code.

FINAL_RECOMMENDATION.md recommends: never auto-flip a verdict; only run blind
re-derivation on FP-verdict warnings; treat disagreement as a human-review flag, not an
override. This script is that mechanism, not just the paragraph describing it.

For each given instance:
  1. Reads the original verdict from its *_classification_result.
  2. If the original verdict is not FP, skips it (no evidence TP needs this check --
     see FINAL_RECOMMENDATION.md point 2).
  3. Otherwise runs blind re-derivation v2 (self_critique.py's build_blind_prompt +
     extract_raw_evidence, same leak-free evidence extraction already validated on the
     33-warning set) and compares the two verdicts.
  4. Agree -> pass, no flag. Disagree -> FLAG for human review.

This script does not need or use true_label -- it works on any warning, verified or not,
because flagging is based only on disagreement between two independent calls, not on
knowing the ground truth. That is what makes it usable on the ~700+ never-manually-
verified warnings, unlike every other script in this folder so far.

Usage:
    python3 review_flagger.py --mode dry_run --id 47 --exp 3       # zero-cost sanity check
    python3 review_flagger.py --mode live --id 47 --exp 3          # one live call
    python3 review_flagger.py --mode live --sample-file ids.csv    # a whole sample
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from self_critique import (  # noqa: E402
    build_blind_prompt,
    extract_raw_evidence,
    find_trace_paths,
    parse_blind_response,
    _load_env_from_dotenv_files,
    REPO_ROOT,
    MODEL,
)

RESULTS_CSV = Path(__file__).resolve().parent / "review_flagger_results.csv"
MASTER_CSV = REPO_ROOT / "code_cure_agent" / "evaluation_results" / "evaluation_results.csv"


def _load_rule_names() -> dict:
    """instanceID -> ruleName, from the master 1000-warning results file. Needed because
    the broader, never-curated warning pool has no teammate_warning_subset.csv row to pull
    ruleName from (that file only covers the 33-warning subset)."""
    out = {}
    if MASTER_CSV.exists():
        with MASTER_CSV.open(newline="") as f:
            for r in csv.DictReader(f):
                out[int(r["instanceID"])] = r.get("ruleName", "")
    return out


_RULE_NAMES = _load_rule_names()


def read_original(clf_path: Path) -> dict:
    text = clf_path.read_text()
    v = re.search(r"Final Verdict:\s*\n?\s*(TP|FP)", text)
    name = clf_path.name
    m = re.match(r"(\d+)_([^_]+)_([A-Za-z0-9]+)_", name)
    return dict(
        verdict=v.group(1) if v else None,
        projectName=m.group(2) if m else "",
        ruleKey=m.group(3) if m else "",
    )


def flag_one(instance_id: int, exp: str, live: bool) -> dict:
    clf_path, hist_path = find_trace_paths(instance_id, exp)
    if clf_path is None:
        return dict(instanceID=instance_id, exp=exp, status="no_classification_result")
    orig = read_original(clf_path)
    if orig["verdict"] != "FP":
        return dict(instanceID=instance_id, exp=exp, projectName=orig["projectName"],
                    ruleKey=orig["ruleKey"], original_verdict=orig["verdict"],
                    status="skipped_not_fp")
    if hist_path is None:
        return dict(instanceID=instance_id, exp=exp, projectName=orig["projectName"],
                    ruleKey=orig["ruleKey"], original_verdict=orig["verdict"],
                    status="no_prompt_history")

    rule_name = _RULE_NAMES.get(instance_id, "")

    if not live:
        raw_evidence = extract_raw_evidence(hist_path.read_text())
        prompt = build_blind_prompt(orig["ruleKey"], rule_name, raw_evidence, "v2")
        return dict(instanceID=instance_id, exp=exp, projectName=orig["projectName"],
                    ruleKey=orig["ruleKey"], original_verdict=orig["verdict"],
                    status="dry_run_ok", prompt_chars=len(prompt))

    _load_env_from_dotenv_files()
    import os
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set; see team_shared/API_KEY_SETUP.md.")
    import openai
    openai.api_key = api_key

    raw_evidence = extract_raw_evidence(hist_path.read_text())
    prompt = build_blind_prompt(orig["ruleKey"], rule_name, raw_evidence, "v2")
    response = openai.ChatCompletion.create(
        model=MODEL, temperature=0, messages=[{"role": "user", "content": prompt}],
    )
    content = response["choices"][0]["message"]["content"]
    parsed = parse_blind_response(content, "v2")
    blind_verdict = parsed["blind_verdict"]
    flagged = blind_verdict != orig["verdict"] and blind_verdict in ("TP", "FP")
    return dict(instanceID=instance_id, exp=exp, projectName=orig["projectName"],
                ruleKey=orig["ruleKey"], original_verdict=orig["verdict"],
                blind_verdict=blind_verdict, flagged="yes" if flagged else "no",
                status="live_ok", blind_reason=parsed.get("reason", ""))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--mode", choices=["dry_run", "live"], default="dry_run")
    p.add_argument("--id", type=int, default=None)
    p.add_argument("--exp", type=str, default=None)
    p.add_argument("--sample-file", type=str, default=None,
                   help="CSV with instanceID,exp columns to process in batch.")
    args = p.parse_args()

    if args.sample_file:
        with open(args.sample_file, newline="") as f:
            targets = [(int(r["instanceID"]), r["exp"]) for r in csv.DictReader(f)]
    elif args.id is not None and args.exp is not None:
        targets = [(args.id, args.exp)]
    else:
        raise SystemExit("Specify --id/--exp or --sample-file")

    live = args.mode == "live"
    rows = []
    for iid, exp in targets:
        row = flag_one(iid, exp, live)
        rows.append(row)
        print(row)

    if live:
        fieldnames = ["instanceID", "exp", "projectName", "ruleKey", "original_verdict",
                      "blind_verdict", "flagged", "status", "blind_reason"]
        existing = []
        if RESULTS_CSV.exists():
            with RESULTS_CSV.open(newline="") as f:
                existing = list(csv.DictReader(f))
        existing_ids = {int(r["instanceID"]) for r in existing}
        new_rows = [r for r in rows if r["instanceID"] not in existing_ids]
        all_rows = existing + new_rows
        with RESULTS_CSV.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            for r in all_rows:
                w.writerow({k: r.get(k, "") for k in fieldnames})
        n_fp = sum(1 for r in all_rows if r.get("status") == "live_ok")
        n_flagged = sum(1 for r in all_rows if r.get("flagged") == "yes")
        print(f"\n{len(all_rows)} total row(s) in {RESULTS_CSV}; "
              f"{n_fp} FP-verdict warnings checked, {n_flagged} flagged for review "
              f"({n_flagged/n_fp:.1%} of checked)" if n_fp else "")


if __name__ == "__main__":
    main()
