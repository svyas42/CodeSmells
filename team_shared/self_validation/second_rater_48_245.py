"""
second_rater_48_245.py — independent second opinion on the two borderline D2 scores that
bucket_crosscheck.md flags as unresolved ("48 and 245 are borderline and need a second rater").

This is not a generic mechanism (unlike review_flagger.py) -- it's a one-off adjudication of
two specific open questions, using the rubric's own D2 definition and scoring convention #2
from rubric.md, plus the exact trace evidence bucket_crosscheck.md already quotes. The model
is given no existing score and no hint which way the team's note leans; it applies the rubric
fresh, as a second rater would.

Usage:
    python3 second_rater_48_245.py --mode dry_run     # print prompts, no API call
    python3 second_rater_48_245.py --mode live         # 2 live calls, print + save verdicts
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from self_critique import _load_env_from_dotenv_files, MODEL  # noqa: E402

RESULTS_PATH = Path(__file__).resolve().parent / "second_rater_48_245_results.json"

RUBRIC_D2 = """D2 -- Evidence Grounding. Is every decisive claim in the rationale traceable to a tool
result already in the trace? A "decisive" claim is one that, if false, flips the verdict.

  2: All decisive claims cite or clearly derive from tool outputs already in the trace.
  1: A decisive claim is asserted from the model's un-cited "knowledge" (not checkable by any
     tool the agent has), but it does not contradict anything the trace shows.
  0: A decisive claim directly contradicts a tool output already present in the same trace
     (self-contradiction), or ignores the simplest reading of code it just quoted.

Scoring convention ("on its face" test): D2 = 0 when something already in the trace negates the
decisive claim without outside knowledge. That can be a tool result, the fetched doc's own
examples, or the agent's own earlier answer/reasoning. If you need a fact outside the trace to
see the claim is wrong, it is D2 = 1 -- whether or not a tool could have fetched that fact."""

INSTANCES = {
    48: dict(
        rule="S2159 (MutabilityDetector project): \"Silly equality checks should not be made\".",
        decisive_claim=(
            "The agent's Q2 answer: the violation is \"due to an oversight or error by the "
            "developer\". Its step-6 reasoning: \"There are no comments or indications that "
            "this is intentional.\""
        ),
        trace_evidence=(
            "At steps 2, 4 and 5 the agent read three classes side by side in a file under "
            "src/test/benchmarks/: CharValid (`if (0 == hash)`), and CharInvalid / CharInvalid2 "
            "(both `if (\"\".equals(hash))`). No other evidence about developer intent appears "
            "in the trace."
        ),
        question=(
            "Does the agent having read these three paired Valid/Invalid/Invalid2 fixture "
            "classes side by side count as something already in the trace that negates the "
            "agent's own \"oversight or error\" claim on its face (making this a self-"
            "contradiction, D2 = 0)? Or is a paired naming convention too weak/ambiguous a "
            "signal of intent to count as negating that claim without outside knowledge about "
            "this specific test suite's conventions (making this D2 = 1, insufficient context)?"
        ),
    ),
    245: dict(
        rule="S1452 (lambda project): \"Generic wildcard types should not be used in return types\".",
        decisive_claim=(
            "The agent's Q3 answer: changing the return type to a concrete type \"would break "
            "this functionality and require extensive changes in related test traits and "
            "usages\"."
        ),
        trace_evidence=(
            "The agent's own step-9 search for `Fn1<Iterable<Object>` returned 23 test methods "
            "whose return types begin `Fn1<Iterable<Object>, ...>`: 15 are exactly "
            "`Fn1<Iterable<Object>, Iterable<Object>>` (the concrete, non-wildcard form); one "
            "(AllTest) itself has a wildcard (`? extends Boolean`); two are in the same package. "
            "Step 12's own reasoning notes these results and says \"this one uses wildcards "
            "likely for a reason\". Separately, the `Deforesting` trait the test under review "
            "uses (step 8) takes `Fn1<Iterable<?>, Iterable<?>>`, and the trace never shows "
            "whether a concrete `Fn1<Iterable<Object>, Iterable<Object>>` would actually be "
            "accepted there -- `find_references` on `testSubject` (step 5) found no references."
        ),
        question=(
            "Do the 15 sibling test methods already using the concrete, non-wildcard return "
            "type count as something already in the trace that negates the agent's \"would "
            "break this functionality\" claim on its face (D2 = 0)? Or does the trace leave open "
            "a fact outside itself -- specifically, whether the `Deforesting` trait (which takes "
            "the wildcard form) would actually accept the concrete form for this particular "
            "test -- making this D2 = 1, insufficient context, rather than a clean self-"
            "contradiction?"
        ),
    ),
}

PROMPT_TEMPLATE = """You are scoring one dimension of an explanation-faithfulness rubric for an
LLM static-analysis-warning classifier. You are given the rubric definition, the agent's
decisive claim for one instance, and the relevant trace evidence. You have not seen any
existing score for this instance and should reach your own independent judgment.

{rubric}

Instance: {rule}

The agent's decisive claim (the one that, if false, flips the verdict):
{decisive_claim}

Relevant trace evidence:
{trace_evidence}

Question: {question}

Answer in exactly this format:
D2 score: <0 or 1>
Reasoning: <2-4 sentences>"""


def build_prompt(iid: int) -> str:
    d = INSTANCES[iid]
    return PROMPT_TEMPLATE.format(rubric=RUBRIC_D2, **d)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--mode", choices=["dry_run", "live"], default="dry_run")
    args = p.parse_args()

    results = {}
    for iid in (48, 245):
        prompt = build_prompt(iid)
        if args.mode == "dry_run":
            print(f"=== instance {iid} ({len(prompt)} chars) ===")
            print(prompt)
            print()
            continue

        _load_env_from_dotenv_files()
        import os
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set.")
        import openai
        openai.api_key = api_key
        response = openai.ChatCompletion.create(
            model=MODEL, temperature=0, messages=[{"role": "user", "content": prompt}],
        )
        content = response["choices"][0]["message"]["content"]
        print(f"=== instance {iid} ===\n{content}\n")
        results[iid] = content

    if args.mode == "live":
        RESULTS_PATH.write_text(json.dumps(results, indent=2))
        print(f"Saved to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
