"""
self_consistency_live.py — Person B, Experiment 1: live repeated-classification
self-consistency (RQ1 / RQ2), against the 33-warning evaluation set in
team_shared/Retracing/teammate_warning_subset.csv.

Contributed by Sameeksha (Person D) to help unblock Person B's workstream, which so
far only had a proposal-stage demo (`self_consistency_demo.py`) using illustrative,
non-real verdicts, with no live API code.

WHAT THIS TESTS, PRECISELY (read before running or writing this up):
  Each warning's real *_prompt_history file is a sequence of "ChatSequence" dumps --
  this agent framework re-sends the FULL accumulated conversation on every turn, so
  each dump is a complete snapshot, and the LAST one is exactly the single USER
  message (there is no separate system message; confirmed by the "1 messages" /
  USER-only header on every block) that the real agent faced the moment it chose to
  call `give_final_verdict` (or, for a few warnings, whatever command it chose at that
  point) -- same rule docs, same code it read, same Q1-Q3 it already answered, same
  "commands remaining" count.

  This script extracts that EXACT final-turn prompt verbatim and resends it, byte for
  byte, to gpt-4.1-mini-2025-04-14 at temperature 0, REPEATS times. It asks the real
  research question Experiment 1 is meant to answer: "given the identical context the
  original agent had, is the final decision step deterministic?"

  It is NOT a live replay of the full multi-turn ReAct tool-calling loop from scratch
  (evidence-gathering, file reads, etc.) -- that would require actually running
  CodeCureAgent's Docker agent against each repo, a separate, much larger task. Report
  it that way in RQ1/RQ2 writeups: "stability of the final decision given fixed,
  previously-gathered context," not "stability of the full agent pipeline."

  Because the resent prompt still lists "determine your next action" with multiple
  commands available (not just give_final_verdict), a repeat CAN come back choosing a
  different command (e.g. deciding to gather more evidence instead of deciding). That
  itself is a legitimate, reportable self-consistency finding -- it is recorded as
  OTHER:<command_name> rather than coerced into TP/FP, and counts as a "flip" of a
  more extreme kind (abandoning the decision, not just reversing it) when scoring
  agreement.

Two modes:

  dry_run (default, zero API cost)
      Extracts and prints the exact final-turn prompt that WOULD be sent, for a sanity
      check, without calling the API.

  live
      Requires OPENAI_API_KEY in the environment (see team_shared/API_KEY_SETUP.md).
      Calls gpt-4.1-mini-2025-04-14 at temperature 0, REPEATS times (default 5), for
      one warning (--id) or the full 33-warning set (--all). Writes/upserts results to
      self_consistency_results.csv, keyed by instanceID.

Usage:
    python3 self_consistency_live.py --mode dry_run --id 22            # zero-cost sanity check
    python3 self_consistency_live.py --mode live --id 22 --repeats 5   # 5 live calls, one warning
    python3 self_consistency_live.py --mode live --all --repeats 5     # 165 live calls, full set
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CCA = REPO_ROOT / "code_cure_agent"
OUTPUTS = CCA / "evaluation_results" / "evaluation_outputs"
SUBSET_CSV = REPO_ROOT / "team_shared" / "Retracing" / "teammate_warning_subset.csv"
RESULTS_CSV = Path(__file__).resolve().parent / "self_consistency_results.csv"

MODEL = "gpt-4.1-mini-2025-04-14"  # must match the paper / run_on_dataset.sh default
DEFAULT_REPEATS = 5

_CHATSEQ_SPLIT = "============== ChatSequence =============="
_BLOCK_END = re.compile(r"\n=+\s*\Z")
_USER_HEADER = re.compile(r"^\s*Length:.*?\n------------------ USER ------------------\n", re.DOTALL)


def load_subset() -> list[dict]:
    with SUBSET_CSV.open(newline="") as f:
        return list(csv.DictReader(f, dialect=csv.unix_dialect))


def find_trace_paths(instance_id: int, exp: str) -> tuple[Path | None, Path | None]:
    exp_dir = OUTPUTS / f"experiment_{exp}"
    clf = next(iter(sorted((exp_dir / "classification").glob(f"{instance_id}_*_classification_result"))), None)
    hist = next(iter(sorted((exp_dir / "classification" / "prompt_history").glob(f"{instance_id}_*_prompt_history"))), None)
    return clf, hist


def extract_final_turn_prompt(prompt_history_text: str) -> str:
    """Pulls out the LAST ChatSequence block's USER message verbatim -- the exact
    prompt the real agent faced at its final decision point (see module docstring)."""
    blocks = [b for b in prompt_history_text.split(_CHATSEQ_SPLIT) if b.strip()]
    if not blocks:
        raise ValueError("No ChatSequence blocks found in prompt_history")
    last = blocks[-1]
    last = _BLOCK_END.sub("", last).strip("\n")
    m = _USER_HEADER.match(last)
    if not m:
        # Fall back to the whole block if the header shape ever changes, rather than
        # silently sending nothing.
        return last.strip()
    return last[m.end():].strip()


_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def parse_agent_response(text: str) -> dict:
    """Parses the agent's own real JSON response format: {"thoughts": ..., "command":
    {"name": ..., "args": {...}}}. Returns outcome="TP"/"FP" if the chosen command was
    give_final_verdict, else outcome="OTHER:<command_name>" -- a repeat choosing to
    keep gathering evidence instead of deciding is itself a self-consistency result,
    not an error."""
    fence = _JSON_FENCE.search(text)
    raw = fence.group(1) if fence else text.strip()
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return dict(outcome="PARSE_ERROR", command_name="", verdict="", reason="", raw_response=text)
    command = obj.get("command", {}) if isinstance(obj, dict) else {}
    name = command.get("name", "")
    args = command.get("args", {}) if isinstance(command, dict) else {}
    if name == "give_final_verdict":
        verdict = str(args.get("verdict", "")).strip().upper()
        if verdict not in ("TP", "FP"):
            return dict(outcome="PARSE_ERROR", command_name=name, verdict=verdict, reason="", raw_response=text)
        return dict(outcome=verdict, command_name=name, verdict=verdict, reason=str(args.get("reason", "")), raw_response="")
    return dict(outcome=f"OTHER:{name}", command_name=name, verdict="", reason="", raw_response="")


def _load_env_from_dotenv_files() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for candidate in (CCA / ".env", CCA / "agent_core" / ".env"):
        if candidate.exists():
            load_dotenv(candidate, override=False)


def repeat_classify_live(instance_id: int, exp: str, repeats: int) -> dict:
    _load_env_from_dotenv_files()
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. See team_shared/API_KEY_SETUP.md. Refusing to "
            "silently fall back to dry_run so no one mistakes a dry-run projection for "
            "a live result."
        )
    import openai  # local import: only required for live mode
    openai.api_key = api_key

    _clf_path, hist_path = find_trace_paths(instance_id, exp)
    if hist_path is None:
        raise FileNotFoundError(f"No prompt_history found for instance {instance_id} / experiment_{exp}")
    prompt = extract_final_turn_prompt(hist_path.read_text())

    outcomes = []
    for _ in range(repeats):
        response = openai.ChatCompletion.create(
            model=MODEL,
            temperature=0,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response["choices"][0]["message"]["content"]
        outcomes.append(parse_agent_response(content)["outcome"])

    counts = Counter(outcomes)
    majority_outcome, majority_count = counts.most_common(1)[0]
    return dict(
        outcomes=outcomes,
        majority_outcome=majority_outcome,
        agreement_rate=round(majority_count / repeats, 4),
    )


def _load_existing_rows(path: Path) -> dict[int, dict]:
    if not path.exists():
        return {}
    with path.open(newline="") as f:
        return {int(row["instanceID"]): row for row in csv.DictReader(f)}


FIELDNAMES = [
    "instanceID", "subset", "error_bucket", "projectName", "ruleKey", "ruleType",
    "agent_classification", "true_label", "repeats", "outcomes", "majority_outcome",
    "agreement_rate", "majority_matches_original", "majority_matches_true",
]


def run(mode: str, instance_id: int | None, run_all: bool, repeats: int) -> None:
    subset = load_subset()
    if instance_id is not None:
        targets = [r for r in subset if int(r["instanceID"]) == instance_id]
        if not targets:
            raise SystemExit(f"instanceID {instance_id} not found in {SUBSET_CSV}")
    elif run_all:
        targets = subset
    else:
        raise SystemExit("Specify --id <N> or --all")

    existing_rows = _load_existing_rows(RESULTS_CSV)

    for row in targets:
        iid = int(row["instanceID"])
        exp = row["experimentNumber"]

        if mode == "dry_run":
            _clf_path, hist_path = find_trace_paths(iid, exp)
            if hist_path is None:
                print(f"id {iid}: NO prompt_history found -- would raise FileNotFoundError at live time")
                continue
            prompt = extract_final_turn_prompt(hist_path.read_text())
            print(f"=== id {iid} ({row['projectName']}/{row['ruleKey']}) -- extracted final-turn prompt OK, "
                  f"{len(prompt)} chars, would call {MODEL} x{repeats} at temperature 0 ===")
            continue

        result = repeat_classify_live(iid, exp, repeats)
        original = row["agent_classification"]
        true_label = row["true_label"]
        existing_rows[iid] = {
            "instanceID": str(iid),
            "subset": row["subset"],
            "error_bucket": row.get("error_bucket", ""),
            "projectName": row["projectName"],
            "ruleKey": row["ruleKey"],
            "ruleType": row.get("ruleType", ""),
            "agent_classification": original,
            "true_label": true_label,
            "repeats": str(repeats),
            "outcomes": "|".join(result["outcomes"]),
            "majority_outcome": result["majority_outcome"],
            "agreement_rate": str(result["agreement_rate"]),
            "majority_matches_original": "yes" if result["majority_outcome"] == original else "no",
            "majority_matches_true": "yes" if result["majority_outcome"] == true_label else "no",
        }
        print(f"id {iid} ({row['projectName']}/{row['ruleKey']}): outcomes={result['outcomes']} "
              f"agreement={result['agreement_rate']:.0%} majority={result['majority_outcome']} "
              f"(original={original}, true={true_label})")

    if mode != "dry_run":
        RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
        with RESULTS_CSV.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            for iid in sorted(existing_rows):
                writer.writerow(existing_rows[iid])
        print(f"\nWrote {len(existing_rows)} total row(s) to {RESULTS_CSV}")

        halluc = [r for r in existing_rows.values() if r["error_bucket"] == "hallucination"]
        controls = [r for r in existing_rows.values() if r["subset"] != "hallucination" and r["subset"] != ""]
        if halluc:
            avg = sum(float(r["agreement_rate"]) for r in halluc) / len(halluc)
            print(f"Hallucination bucket (n={len(halluc)}): mean agreement rate = {avg:.1%}")
        if controls:
            avg = sum(float(r["agreement_rate"]) for r in controls) / len(controls)
            print(f"Control bucket (n={len(controls)}): mean agreement rate = {avg:.1%}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["dry_run", "live"], default="dry_run")
    parser.add_argument("--id", type=int, default=None, help="Single instanceID to run")
    parser.add_argument("--all", action="store_true", help="Run all 33 warnings in the evaluation set")
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS, help=f"Repeats per warning (default {DEFAULT_REPEATS})")
    args = parser.parse_args()
    run(args.mode, args.id, args.all, args.repeats)


if __name__ == "__main__":
    main()
