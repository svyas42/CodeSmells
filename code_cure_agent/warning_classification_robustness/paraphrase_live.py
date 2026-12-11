"""
paraphrase_live.py -- Person B, Experiment 2: prompt-paraphrase sensitivity (RQ1 / RQ2).

Builds on self_consistency_live.py (Experiment 1). For each of the 33 warnings it takes the
SAME exact final-turn prompt that Experiment 1 replays, swaps ONLY the wording of the three
classification questions (Q1-Q3) for a paraphrased variant from paraphrase_variants.json, and
resends it to gpt-4.1-mini-2025-04-14 at temperature 0 (same as the original agent and Exp 1).

Scope (state this in the write-up): the agent's previously recorded ANSWERS to Q1-Q3, the
code it read, rule docs, etc. are all unchanged. So this measures "sensitivity of the final
decision to how the questions are worded, given fixed gathered context", not a full re-run
of the agent with paraphrased questions from the first turn.

Two variants (see paraphrase_variants.json / PARAPHRASE_CHECK.md):
  v1_lexical      synonym substitution, same structure
  v2_restructure  clause reordering / voice change

Comparison baseline: the Experiment 1 majority verdict for the same warning
(self_consistency_results.csv). A paraphrase flip on a warning that was 5/5 stable in Exp 1
is attributable to wording; a flip on an already-unstable warning may just be noise -- the
analysis script (rq2_analysis.py) reports both.

Usage:
    python3 paraphrase_live.py --mode dry_run --all                    # zero cost: verifies every swap
    python3 paraphrase_live.py --mode live --id 22 --variant v1_lexical
    python3 paraphrase_live.py --mode live --all --repeats 3           # 33 x 2 variants x 3 = 198 calls
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from collections import Counter
from pathlib import Path

import self_consistency_live as sc

HERE = Path(__file__).resolve().parent
VARIANTS_JSON = HERE / "paraphrase_variants.json"
RESULTS_CSV = HERE / "paraphrase_results.csv"
DEFAULT_REPEATS = 3
VARIANT_NAMES = ("v1_lexical", "v2_restructure")

FIELDNAMES = [
    "instanceID", "variant", "subset", "group", "projectName", "ruleKey",
    "agent_classification", "true_label", "questions_swapped", "repeats", "outcomes",
    "majority_outcome", "agreement_rate", "exp1_majority", "flipped_vs_exp1",
    "flipped_vs_original", "majority_matches_true",
]


def group_of(row: dict) -> str:
    """hallucination / sound_TP / sound_FP -- the three RQ2 groups."""
    if row["subset"] == "hallucination":
        return "hallucination"
    return f"sound_{row['agent_classification']}"


def load_variants() -> dict:
    data = json.loads(VARIANTS_JSON.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


def paraphrase_prompt(prompt: str, variants: dict, variant: str) -> tuple[str, list[str]]:
    """Replace each original question string with its paraphrase. Returns the new prompt
    and the list of question IDs actually swapped (some final turns don't contain all 3)."""
    swapped = []
    for q in ("Q1", "Q2", "Q3"):
        orig, new = variants["original"][q], variants[variant][q]
        if orig in prompt:
            prompt = prompt.replace(orig, new)
            swapped.append(q)
    return prompt, swapped


def load_exp1() -> dict[int, dict]:
    if not sc.RESULTS_CSV.exists():
        return {}
    with sc.RESULTS_CSV.open(newline="") as f:
        return {int(r["instanceID"]): r for r in csv.DictReader(f)}


def call_live(prompt: str, repeats: int) -> list[str]:
    sc._load_env_from_dotenv_files()
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. See team_shared/API_KEY_SETUP.md.")
    import openai  # openai==0.27.8, same client the agent uses
    openai.api_key = api_key
    outcomes = []
    for _ in range(repeats):
        resp = openai.ChatCompletion.create(
            model=sc.MODEL, temperature=0, messages=[{"role": "user", "content": prompt}],
        )
        outcomes.append(sc.parse_agent_response(resp["choices"][0]["message"]["content"])["outcome"])
    return outcomes


def run(mode: str, instance_id: int | None, run_all: bool, variant_arg: str, repeats: int) -> None:
    variants = load_variants()
    subset = sc.load_subset()
    if instance_id is not None:
        targets = [r for r in subset if int(r["instanceID"]) == instance_id]
        if not targets:
            raise SystemExit(f"instanceID {instance_id} not in subset")
    elif run_all:
        targets = subset
    else:
        raise SystemExit("Specify --id <N> or --all")
    chosen = VARIANT_NAMES if variant_arg == "all" else (variant_arg,)

    exp1 = load_exp1()
    existing: dict[tuple[int, str], dict] = {}
    if RESULTS_CSV.exists():
        with RESULTS_CSV.open(newline="") as f:
            existing = {(int(r["instanceID"]), r["variant"]): r for r in csv.DictReader(f)}

    for row in targets:
        iid = int(row["instanceID"])
        _clf, hist = sc.find_trace_paths(iid, row["experimentNumber"])
        if hist is None:
            print(f"id {iid}: NO prompt_history -- skipped")
            continue
        base = sc.extract_final_turn_prompt(hist.read_text())
        for variant in chosen:
            prompt, swapped = paraphrase_prompt(base, variants, variant)
            if mode == "dry_run":
                delta = len(prompt) - len(base)
                print(f"id {iid:>3} {variant:<15} swapped={','.join(swapped) or 'NONE':<9} "
                      f"chars {len(base)} -> {len(prompt)} ({delta:+d})")
                continue
            if not swapped:
                print(f"id {iid} {variant}: no questions to swap -- skipped")
                continue
            outcomes = call_live(prompt, repeats)
            counts = Counter(outcomes)
            maj, n = counts.most_common(1)[0]
            e1 = exp1.get(iid, {}).get("majority_outcome", "")
            existing[(iid, variant)] = {
                "instanceID": iid, "variant": variant, "subset": row["subset"],
                "group": group_of(row), "projectName": row["projectName"], "ruleKey": row["ruleKey"],
                "agent_classification": row["agent_classification"], "true_label": row["true_label"],
                "questions_swapped": ",".join(swapped), "repeats": repeats,
                "outcomes": "|".join(outcomes), "majority_outcome": maj,
                "agreement_rate": round(n / repeats, 4), "exp1_majority": e1,
                "flipped_vs_exp1": ("yes" if maj != e1 else "no") if e1 else "",
                "flipped_vs_original": "yes" if maj != row["agent_classification"] else "no",
                "majority_matches_true": "yes" if maj == row["true_label"] else "no",
            }
            print(f"id {iid} {variant}: {outcomes} majority={maj} (exp1={e1 or '?'}, "
                  f"original={row['agent_classification']}, true={row['true_label']})")

    if mode == "live":
        with RESULTS_CSV.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDNAMES)
            w.writeheader()
            for key in sorted(existing):
                w.writerow(existing[key])
        print(f"\nWrote {len(existing)} row(s) to {RESULTS_CSV.name}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["dry_run", "live"], default="dry_run")
    ap.add_argument("--id", type=int)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--variant", choices=[*VARIANT_NAMES, "all"], default="all")
    ap.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    a = ap.parse_args()
    run(a.mode, a.id, a.all, a.variant, a.repeats)


if __name__ == "__main__":
    main()
