#!/usr/bin/env python3
"""
Runs the remaining blind re-derivation v2 checks for Person A (Ishwarya).

What it does:
  1. Reads teammate_warning_subset.csv (the full 33-warning locked set).
  2. Reads blind_rederivation_results.csv (whatever's already been run).
  3. Computes which instanceIDs do NOT yet have a blind_version=v2 row.
  4. Runs, once each:
       python3 self_critique.py --mode blind_rederive --id <N> --blind-version v2
     for every ID still missing, in increasing numeric order.
  5. Logs each result (success/failure + stdout/stderr tail) to run_remaining_v2.log
     so a crash partway through doesn't lose track of what's done.

Usage:
    Put this file in the same directory as self_critique.py,
    teammate_warning_subset.csv, and blind_rederivation_results.csv
    (i.e. team_shared/self_validation/), with OPENAI_API_KEY already set
    per team_shared/API_KEY_SETUP.md, then run:

        python3 run_remaining_v2.py

    Add --dry-run first to just print the ID list without calling the API:

        python3 run_remaining_v2.py --dry-run

Safe to re-run: if it's interrupted partway through, blind_rederivation_results.csv
will already contain v2 rows for whatever finished, so a second run will only
pick up the IDs still missing.
"""
import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

SUBSET_CSV = Path("teammate_warning_subset.csv")
RESULTS_CSV = Path("blind_rederivation_results.csv")
LOG_PATH = Path("run_remaining_v2.log")
BLIND_VERSION = "v2"


def load_ids(path, id_col="instanceID"):
    with open(path, newline="") as f:
        return [row[id_col] for row in csv.DictReader(f)]


def compute_remaining():
    if not SUBSET_CSV.exists():
        sys.exit(f"ERROR: {SUBSET_CSV} not found in current directory.")
    if not RESULTS_CSV.exists():
        sys.exit(f"ERROR: {RESULTS_CSV} not found in current directory.")

    all_ids = load_ids(SUBSET_CSV)

    with open(RESULTS_CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    done_v2 = {r["instanceID"] for r in rows if r.get("blind_version") == BLIND_VERSION}

    remaining = [i for i in all_ids if i not in done_v2]
    # numeric sort for a readable/predictable run order
    remaining.sort(key=int)
    return remaining, all_ids, done_v2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                         help="Just print the remaining IDs, don't call self_critique.py")
    parser.add_argument("--sleep", type=float, default=1.0,
                         help="Seconds to sleep between calls (default 1.0, be nice to the API)")
    args = parser.parse_args()

    remaining, all_ids, done_v2 = compute_remaining()

    print(f"Full locked set: {len(all_ids)} warnings")
    print(f"Already have blind_version={BLIND_VERSION}: {len(done_v2)} -> {sorted(done_v2, key=int)}")
    print(f"Remaining to run: {len(remaining)} -> {remaining}")

    if args.dry_run:
        print("\n--dry-run set: not calling self_critique.py.")
        return

    if not Path("self_critique.py").exists():
        sys.exit("ERROR: self_critique.py not found in current directory. "
                  "Run this script from team_shared/self_validation/.")

    with open(LOG_PATH, "a") as log:
        log.write(f"\n=== run_remaining_v2.py started, {len(remaining)} IDs to process ===\n")

        for idx, warning_id in enumerate(remaining, start=1):
            print(f"[{idx}/{len(remaining)}] Running id={warning_id} ...", flush=True)
            cmd = [
                "python3", "self_critique.py",
                "--mode", "blind_rederive",
                "--id", warning_id,
                "--blind-version", BLIND_VERSION,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)

            status = "OK" if result.returncode == 0 else f"FAILED (exit {result.returncode})"
            print(f"    -> {status}")

            log.write(f"\n--- id={warning_id} ({status}) ---\n")
            log.write("CMD: " + " ".join(cmd) + "\n")
            if result.stdout:
                log.write("STDOUT (tail):\n" + "\n".join(result.stdout.splitlines()[-20:]) + "\n")
            if result.stderr:
                log.write("STDERR (tail):\n" + "\n".join(result.stderr.splitlines()[-20:]) + "\n")
            log.flush()

            if result.returncode != 0:
                print(f"    !! id={warning_id} failed — see {LOG_PATH} for details. Continuing with the rest.")

            time.sleep(args.sleep)

    print(f"\nDone. Full log written to {LOG_PATH}.")
    print("Re-run this script any time to pick up only whatever's still missing "
          f"from {RESULTS_CSV} (it recomputes the remaining list each time).")


if __name__ == "__main__":
    main()
