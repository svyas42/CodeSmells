"""Checks and tables for the D1 stress test on the `vague_docs` bucket (Person C, task 3).

    python3 team_shared/faithfulness_rubric/d1_stress_test.py verify
        Checks d1_stress_manual_scoring.csv (the manually checked scores; Claude's draft is
        d1_stress_test.csv) against its sources: every `warning_message` must equal the
        context-specific warning text in that instance's trace, and D1/D2/composite must equal
        misclassification_scores.csv.

    python3 team_shared/faithfulness_rubric/d1_stress_test.py tables
        Prints the `vague_docs` vs other-bucket comparisons in d1_stress_test.md, with
        two-sided Fisher exact p-values. The scores were assigned with the buckets visible
        (see the write-up), so treat the p-values as descriptive. Then lists every row, among
        the 24 misclassifications and the 22 controls, scored D1 = 1 and D2 >= 1. Control
        scores come from control_scores_manual_scoring.csv, not the LLM draft.

Run from the repository root. The scores themselves are judgments recorded in the CSV; this
script does not produce them.
"""
import csv
import os
import re
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import control_scoring_kit as kit  # noqa: E402  (shares trace parsing with the control kit)

HERE = os.path.dirname(os.path.abspath(__file__))
STRESS = os.path.join(HERE, "d1_stress_manual_scoring.csv")
SCORES = os.path.join(HERE, "misclassification_scores.csv")
CONTROLS = os.path.join(HERE, "control_scores_manual_scoring.csv")


def load(path):
    return list(csv.DictReader(open(path, newline="", encoding="utf-8")))


def warning_message(row):
    _, block = kit.final_block(kit.read(row["prompt_history_path"]))
    m = re.search(r"warning text:\s*\n`(.*)`", block)
    return m.group(1) if m else None


def verify():
    rows, scores = kit.load_rows(), {s["instanceID"]: s for s in load(SCORES)}
    stress, problems = load(STRESS), []
    if {s["instanceID"] for s in stress} != set(scores):
        problems.append("instance IDs differ from misclassification_scores.csv")
    for s in stress:
        iid = s["instanceID"]
        if warning_message(rows[iid]) != s["warning_message"]:
            problems.append(f"{iid}: warning_message does not match the trace")
        for col in ("D1_rule_faithfulness", "D2_evidence_grounding", "composite_label"):
            if iid in scores and s[col] != scores[iid][col]:
                problems.append(f"{iid}: {col} is {s[col]!r}, scores file has {scores[iid][col]!r}")
    print(f"Rows checked: {len(stress)}.")
    for p in problems:
        print("PROBLEM", p)
    if not problems:
        print("No problems found.")
    return 1 if problems else 0


def fisher_two_sided(a, b, c, d):
    """Two-sided Fisher exact test for [[a, b], [c, d]] (sum of tables no likelier than this one)."""
    r1, c1, n = a + b, a + c, a + b + c + d
    p = lambda x: comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)  # noqa: E731
    observed = p(a)
    lo, hi = max(0, c1 - (n - r1)), min(r1, c1)
    return sum(p(x) for x in range(lo, hi + 1) if p(x) <= observed * (1 + 1e-9))


def tables():
    stress = load(STRESS)
    vague = [s for s in stress if s["existing_error_bucket"] == "vague_docs"]
    rest = [s for s in stress if s["existing_error_bucket"] != "vague_docs"]
    tests = [
        ("D1 < 2", lambda s: s["D1_rule_faithfulness"] != "2"),
        ("D1 <= 1 and D2 >= 1",
         lambda s: s["D1_rule_faithfulness"] != "2" and s["D2_evidence_grounding"] != "0"),
    ]
    print(f"{'Test':<48} {'vague_docs':>12} {'other':>8} {'Fisher p':>9}  vague_docs IDs flagged")
    for name, f in tests:
        a, c = sum(map(f, vague)), sum(map(f, rest))
        p = fisher_two_sided(a, len(vague) - a, c, len(rest) - c)
        ids = ", ".join(s["instanceID"] for s in vague if f(s)) or "-"
        print(f"{name:<48} {a:>5} / {len(vague):<4} {c:>3} / {len(rest):<3} {p:>9.3f}  {ids}")

    controls = load(CONTROLS)
    unscored = [c["instanceID"] for c in controls if not c["D1_rule_faithfulness"].strip()]
    print(f"\nD1 = 1 and D2 >= 1 as scored, across the 24 misclassifications and"
          f" {len(controls)} controls ({os.path.basename(CONTROLS)}):")
    if unscored:
        print(f"  WARNING: {len(unscored)} controls have no D1 score: {', '.join(unscored)}")
    both = [(s, "misclassification", s["existing_error_bucket"]) for s in stress]
    both += [(c, "control", c["control_group"]) for c in controls]
    for s, kind, group in both:
        if s["D1_rule_faithfulness"] == "1" and s["D2_evidence_grounding"] in {"1", "2"}:
            print(f"  {s['instanceID']:>4} {s['ruleKey']:<6} {kind:<17} {group:<12}"
                  f" D2={s['D2_evidence_grounding']}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in {"verify", "tables"}:
        print(__doc__)
        sys.exit(2)
    sys.exit(verify() if sys.argv[1] == "verify" else tables())
