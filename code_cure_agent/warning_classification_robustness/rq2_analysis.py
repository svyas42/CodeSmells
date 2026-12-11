"""
rq2_analysis.py -- Person B: revised RQ2 design (agreed with Bowen).

Reads the live results of Experiment 1 (self_consistency_results.csv) and, if present,
Experiment 2 (paraphrase_results.csv), and writes rq2_results.md containing:

  * Agreement rate per group: hallucination (agent FP, truth TP), sound-FP (agent FP, truth FP),
    sound-TP (agent TP, truth TP), n=11 each.
  * Comparison A -- hallucination vs sound-FP: both groups were predicted FP, so any difference
    is about whether the verdict was WRONG, not about the predicted class.
    ("Does low consistency predict a wrong verdict?")
  * Comparison B -- sound-TP vs sound-FP: both groups are correct, so any difference is about
    the predicted CLASS alone. ("Does consistency differ by predicted class alone?")
  * Experiment 2 paraphrase flip rates per group, split by whether the warning was fully
    stable in Exp 1 (so wording-induced flips aren't confused with plain run-to-run noise).
  * Warning #22 numbers for the motivating-example slide.
  * The scoped "careful conclusion" caveat.

Statistics (pure Python, no scipy needed; small n, so exact tests):
  * Exact two-sided permutation test on the difference in mean agreement rate.
  * Fisher's exact test (two-sided) on "unstable" (agreement < 1.0) counts.

Usage:  python3 rq2_analysis.py
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP1_CSV = HERE / "self_consistency_results.csv"
EXP2_CSV = HERE / "paraphrase_results.csv"
OUT_MD = HERE / "rq2_results.md"
GROUPS = ("hallucination", "sound_FP", "sound_TP")
EXPECTED_N = 11


def group_of(r: dict) -> str:
    if r["subset"] == "hallucination":
        return "hallucination"
    return f"sound_{r['agent_classification']}"


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def perm_test(a: list[float], b: list[float]) -> float:
    """Exact two-sided permutation p-value for difference in means."""
    pooled, na = a + b, len(a)
    total = sum(pooled)
    obs = abs(mean(a) - mean(b))
    nb = len(b)
    hits = n = 0
    for idx in combinations(range(len(pooled)), na):
        sa = sum(pooled[i] for i in idx)
        d = abs(sa / na - (total - sa) / nb)
        hits += d >= obs - 1e-12
        n += 1
    return hits / n


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Fisher exact, 2x2 [[a,b],[c,d]], two-sided (sum of tables as or less likely)."""
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2

    def p(x):
        return comb(r1, x) * comb(r2, c1 - x) / comb(n, c1)

    p_obs = p(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= p_obs * (1 + 1e-9)))


def q3_answers() -> dict[str, str]:
    """'yes'/'no'/'other' for each warning's recorded Q3 answer in its final-turn prompt."""
    try:
        import self_consistency_live as sc
    except Exception:
        return {}
    out = {}
    for r in sc.load_subset():
        _c, hist = sc.find_trace_paths(int(r["instanceID"]), r["experimentNumber"])
        if hist is None:
            continue
        p = sc.extract_final_turn_prompt(hist.read_text())
        i = p.find("## Answered Questions")
        seg = p[i:p.find("## Give a final verdict", i)] if i >= 0 else ""
        ans = re.findall(r"Answer: (.*)", seg)
        first = ans[2].strip().split()[0].strip(",.").lower() if len(ans) >= 3 else ""
        out[r["instanceID"]] = first if first in ("yes", "no") else "other"
    return out


def fmt_p(p: float) -> str:
    return "n/a" if p != p else (f"{p:.3f}" if p >= 0.001 else "<0.001")


def main() -> None:
    exp1 = read(EXP1_CSV)
    exp2 = read(EXP2_CSV)
    lines: list[str] = ["# RQ2 Results: Self-Consistency vs. Correctness", ""]

    by_g = {g: [r for r in exp1 if group_of(r) == g] for g in GROUPS}
    ag = {g: [float(r["agreement_rate"]) for r in rows] for g, rows in by_g.items()}
    complete = all(len(by_g[g]) == EXPECTED_N for g in GROUPS)

    reps = sorted({r["repeats"] for r in exp1})
    lines += [
        f"**Experiment 1 data:** {len(exp1)} / 33 warnings, repeats per warning: {', '.join(reps) or 'n/a'}."
        + ("" if complete else "  **INCOMPLETE: numbers below are provisional; run the full 33-warning batch.**"),
        "",
        "Setup: final-turn replay of each warning's exact original prompt to gpt-4.1-mini-2025-04-14 "
        "at temperature 0 (the agent's own setting). Measures stability of the final decision given "
        "fixed, previously gathered context, not of the full agent pipeline.",
        "",
        "## Agreement rate by group (Experiment 1)",
        "",
        "| Group | Agent verdict | Truth | n | Mean agreement | Fully stable (100%) | Unstable (<100%) | Majority = original verdict |",
        "|---|---|---|---|---|---|---|---|",
    ]
    meta = {"hallucination": ("FP", "TP"), "sound_FP": ("FP", "FP"), "sound_TP": ("TP", "TP")}
    unstable = {}
    for g in GROUPS:
        rows = by_g[g]
        u = sum(1 for x in ag[g] if x < 1.0)
        unstable[g] = u
        same = sum(1 for r in rows if r["majority_matches_original"] == "yes")
        lines.append(
            f"| {g} | {meta[g][0]} | {meta[g][1]} | {len(rows)} | "
            f"{mean(ag[g]):.1%} | {len(rows) - u} | {u} | {same}/{len(rows)} |"
            if rows else f"| {g} | {meta[g][0]} | {meta[g][1]} | 0 | - | - | - | - |"
        )

    def comparison(title, question, g1, g2):
        a, b = ag[g1], ag[g2]
        out = [f"### {title}", "", f"*{question}*", ""]
        if not a or not b:
            return out + ["Not enough data yet.", ""]
        p_perm = perm_test(a, b)
        p_f = fisher_two_sided(unstable[g1], len(a) - unstable[g1], unstable[g2], len(b) - unstable[g2])
        out += [
            f"- Mean agreement: {g1} {mean(a):.1%} vs {g2} {mean(b):.1%} "
            f"(difference {mean(a) - mean(b):+.1%}); exact permutation test p = {fmt_p(p_perm)}.",
            f"- Unstable warnings: {g1} {unstable[g1]}/{len(a)} vs {g2} {unstable[g2]}/{len(b)}; "
            f"Fisher's exact p = {fmt_p(p_f)}.",
            "",
        ]
        return out

    lines += ["", "## Comparisons", ""]
    lines += comparison(
        "A. Hallucination vs. sound-FP",
        "Does low consistency predict a wrong verdict? (Both groups predicted FP, so predicted class is held fixed.)",
        "hallucination", "sound_FP")
    lines += comparison(
        "B. Sound-TP vs. sound-FP",
        "Does consistency differ by predicted class alone? (Both groups correct, so correctness is held fixed.)",
        "sound_TP", "sound_FP")

    lines += [
        "**How to read A and B together:** a gap in A *without* a comparable gap in B is the "
        "pattern that would support consistency as an error signal. A gap in both would suggest "
        "the agent is just less stable on one class, and A's gap could be a class effect in disguise.",
        "",
        "With n = 11 per group and agreement measured over 5 repeats, these tests have low power: "
        "a non-significant result means \"no evidence of a difference at this sample size\", "
        "not \"no difference\".",
        "",
    ]

    # ---- Experiment 2
    lines += ["## Paraphrase sensitivity (Experiment 2)", ""]
    if not exp2:
        lines += ["No paraphrase results yet (`paraphrase_results.csv` missing).", ""]
    else:
        stable_ids = {r["instanceID"] for r in exp1 if float(r["agreement_rate"]) == 1.0}
        variants = sorted({r["variant"] for r in exp2})
        lines += [
            "Flip = paraphrased-prompt majority verdict differs from the Experiment 1 "
            "(original wording) majority verdict for the same warning.",
            "",
            "| Group | Variant | n | Flips | Flips among Exp-1-stable warnings | Majority correct |",
            "|---|---|---|---|---|---|",
        ]
        for g in GROUPS:
            for v in variants:
                rows = [r for r in exp2 if r["group"] == g and r["variant"] == v]
                if not rows:
                    continue
                flips = sum(r["flipped_vs_exp1"] == "yes" for r in rows)
                st = [r for r in rows if r["instanceID"] in stable_ids]
                sflips = sum(r["flipped_vs_exp1"] == "yes" for r in st)
                corr = sum(r["majority_matches_true"] == "yes" for r in rows)
                lines.append(f"| {g} | {v} | {len(rows)} | {flips} | {sflips}/{len(st)} | {corr}/{len(rows)} |")
        partial = sorted({r["instanceID"] for r in exp2 if r["questions_swapped"] != "Q1,Q2,Q3"}, key=int)
        if partial:
            lines += ["", f"Note: warning{'s' if len(partial) > 1 else ''} {', '.join(partial)} reached the final step before all three "
                      "questions were answered, so only the questions present were paraphrased."]
        lines.append("")

    # ---- Combined stability across every call (Exp 1 + Exp 2)
    calls: dict[str, list[str]] = {}
    for r in exp1:
        calls.setdefault(r["instanceID"], []).extend(r["outcomes"].split("|"))
    for r in exp2:
        calls.setdefault(r["instanceID"], []).extend(r["outcomes"].split("|"))
    gid = {r["instanceID"]: group_of(r) for r in exp1}
    lines += ["## Combined stability across all calls (Exp 1 + Exp 2)", "",
              "| Group | Calls | Verdict counts | Warnings with any disagreement |", "|---|---|---|---|"]
    for g in GROUPS:
        ids = [i for i in calls if gid.get(i) == g]
        allc = [o for i in ids for o in calls[i]]
        cnt = ", ".join(f"{k} {v}" for k, v in sorted(Counter(allc).items()))
        uns = [f"{i} ({', '.join(f'{k} {v}' for k, v in sorted(Counter(calls[i]).items()))})"
               for i in sorted(ids, key=int) if len(set(calls[i])) > 1]
        lines.append(f"| {g} | {len(allc)} | {cnt} | {'; '.join(uns) or 'none'} |")
    lines.append("")

    # ---- Why so stable: verdict vs. the agent's own recorded Q3 answer
    q3 = q3_answers()
    if q3:
        lines += ["## Verdict vs. the agent's own recorded Q3 answer", "",
                  "Q3 asks whether the violation can be fixed without breaking important functionality. "
                  "Its recorded answer is part of the fixed context every replay sees.", "",
                  "| Group | Q3 answered \"No\" | Q3 answered \"Yes\" | Other / not reached |", "|---|---|---|---|"]
        for g in GROUPS:
            vals = [q3[i] for i in q3 if gid.get(i) == g]
            lines.append(f"| {g} | {vals.count('no')} | {vals.count('yes')} | {len(vals) - vals.count('no') - vals.count('yes')} |")
        lines.append("")

    # ---- Warning 22
    w22 = next((r for r in exp1 if r["instanceID"] == "22"), None)
    w22p = [r for r in exp2 if r["instanceID"] == "22"]
    lines += ["## Warning #22 (motivating example)", ""]
    if w22:
        lines.append(
            f"- Experiment 1: outcomes `{w22['outcomes']}` over {w22['repeats']} repeats, "
            f"agreement {float(w22['agreement_rate']):.0%}, majority {w22['majority_outcome']} "
            f"(original agent: {w22['agent_classification']}, ground truth: {w22['true_label']})."
        )
    for r in w22p:
        lines.append(f"- Experiment 2 ({r['variant']}): outcomes `{r['outcomes']}`, majority {r['majority_outcome']}.")
    lines += ["", "Use these numbers to finish `motivating_example_warning_22.md` and its slide.", ""]

    # ---- Caveat
    lines += [
        "## Scope of the conclusion (careful-conclusion caveat)",
        "",
        "All 11 known hallucination cases in our evaluation set are in the same direction: the agent "
        "said **FP** (suppress) on warnings whose ground truth is **TP** (should be fixed). There are no "
        "TP-direction hallucinations (agent says TP, truth FP) in the set. Whatever Comparison A shows, "
        "positive or null, therefore holds only for **false-FP errors**. It says nothing about whether "
        "self-consistency would or would not flag wrong TP verdicts, and we make no symmetric TP/FP claim. "
        "Comparison B is reported so a reader can check whether any gap in A is just a class effect.",
        "",
    ]

    OUT_MD.write_text("\n".join(lines))
    print("\n".join(lines))
    print(f"\n[wrote {OUT_MD.name}]")


if __name__ == "__main__":
    main()
