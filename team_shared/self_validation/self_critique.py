"""
self_critique.py — Person D self-validation mechanism (RQ4).

Implements the self-critique re-check designed in DESIGN.md and
self_critique_prompt_template.md, against the 33-warning evaluation set in
team_shared/Retracing/teammate_warning_subset.csv.

Two modes:

  dry_run (default, zero API cost)
      Uses DRY_RUN_PROJECTIONS below — a hand-analysis of each warning's own
      *_classification_result (and, for the two cases noted inline, its
      *_prompt_history) performed against the already-saved CodeCureAgent logs.
      This is a projection of what the self-critique call would find, not a live
      model call. Every row is traceable to the quoted evidence in its
      `evidence_quote` field.

  live
      Requires OPENAI_API_KEY in the environment (see team_shared/API_KEY_SETUP.md).
      Builds the prompt from self_critique_prompt_template.md (v1, default) or
      self_critique_prompt_template_v2.md (--prompt-version v2) and the warning's
      actual *_classification_result + *_prompt_history files, calls
      gpt-4.1-mini-2025-04-14 at temperature 0, and parses the response.
      Does NOT fall back silently to dry_run if the key is missing — this is
      intentional, so nobody accidentally thinks they ran a live experiment.

      v1 live-tested at 0/11 (0%) hallucination catch rate across all 33 warnings
      (see dry_run_findings.md). v2 is an A/B variant targeting two specific flaws
      found in v1's wording (see self_critique_prompt_template_v2.md) -- same
      model, same warnings, meant to isolate whether the null result was a
      prompt-wording problem or a model/architecture limitation. Live results from
      both versions land in the same live_run_results.csv, distinguished by the
      prompt_version column, so they can be compared directly.

Usage:
    python3 self_critique.py                                  # dry run -> dry_run_results.csv
    python3 self_critique.py --mode live --id 262              # v1 (default)
    python3 self_critique.py --mode live --id 262 --prompt-version v2
"""

from __future__ import annotations

import argparse
import csv
import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CCA = REPO_ROOT / "code_cure_agent"
OUTPUTS = CCA / "evaluation_results" / "evaluation_outputs"
SUBSET_CSV = REPO_ROOT / "team_shared" / "Retracing" / "teammate_warning_subset.csv"
PROMPT_TEMPLATE_PATHS = {
    "v1": Path(__file__).resolve().parent / "self_critique_prompt_template.md",
    "v2": Path(__file__).resolve().parent / "self_critique_prompt_template_v2.md",
}
BLIND_TEMPLATE_PATHS = {
    "v1": Path(__file__).resolve().parent / "blind_rederivation_prompt_template.md",
    "v2": Path(__file__).resolve().parent / "blind_rederivation_prompt_template_v2.md",
}
QUESTIONS_DIR = CCA / "agent_config_and_prompt_files" / "classification_prompt_files" / "questions_prompt_parts"
RESULTS_CSV = Path(__file__).resolve().parent / "dry_run_results.csv"
LIVE_RESULTS_CSV = Path(__file__).resolve().parent / "live_run_results.csv"
BLIND_RESULTS_CSV = Path(__file__).resolve().parent / "blind_rederivation_results.csv"

MODEL = "gpt-4.1-mini-2025-04-14"  # must match the paper / run_on_dataset.sh default


# ---------------------------------------------------------------------------
# Dry-run projections: one entry per warning in the 33-warning evaluation set.
#
# decision      KEEP | FLIP | ABSTAIN
# confidence    high | moderate  (how directly the contradiction is quotable
#               from the saved classification_result/prompt_history alone,
#               vs. needing a live call against the full trace to confirm)
# evidence_quote  the specific text the self-critique step would be checking
#                 against
# rationale     why that leads to this decision
# ---------------------------------------------------------------------------

DRY_RUN_PROJECTIONS: dict[int, dict] = {
    # --- Hallucination set (11) ---
    22: dict(decision="FLIP", confidence="high",
        evidence_quote="Q1 confirms wait() is not inside a while loop (matches fetched rule "
                        "doc's noncompliant example). Q3 then claims wrapping it 'would "
                        "require adding new state or logic that does not exist' — but the "
                        "same fetched doc's compliant example is just `while(cond){ wait(); }`, "
                        "needing no new state.",
        rationale="Q3's unfixability claim is contradicted by the rule documentation already "
                   "fetched earlier in the same trace (confirmed via prompt_history by the "
                   "faithfulness rubric; see team_shared/faithfulness_rubric/rubric.md)."),
    62: dict(decision="FLIP", confidence="moderate",
        evidence_quote="Q1: 'the rule violation is correctly raised' (MD5 is a real weak-hash "
                        "hotspot). Q3: 'cannot be fixed... spread across multiple files and "
                        "usages' — but no specific additional file or usage is quoted anywhere "
                        "in the classification_result.",
        rationale="The unfixability claim is unsupported by any quoted evidence in the saved "
                   "classification_result. A live self-critique call against the full "
                   "prompt_history is needed to confirm whether 'multiple files' was ever "
                   "actually read, or asserted without basis."),
    138: dict(decision="FLIP", confidence="high",
        evidence_quote="Q1: '(double) is required because Math.sqrt only accepts a double "
                        "argument... removing the cast would cause a compilation error.'",
        rationale="Java silently widens int to double at a method call; an explicit cast is "
                   "never required for that conversion. This is checkable directly against "
                   "the quoted code without any new information."),
    141: dict(decision="FLIP", confidence="high",
        evidence_quote="Agent reads `Arrays.asList(new Float[] {...})` at the flagged line "
                        "(prompt_history), then Q1 claims 'asList... is a custom method... not "
                        "a varargs parameter.'",
        rationale="Directly contradicts the fully-qualified `Arrays.` call already read in the "
                   "same trace. Independently confirmed by the faithfulness rubric pilot "
                   "(team_shared/faithfulness_rubric/pilot_scores.csv, instance 141)."),
    178: dict(decision="FLIP", confidence="moderate",
        evidence_quote="Q2: '...a common pattern to quickly fail tests...' Q3: 'Changing this "
                        "to throw NamingException... would require modifying callers and test "
                        "code, potentially breaking existing test behavior' — no caller is "
                        "quoted.",
        rationale="The unfixability claim is unsupported by any quoted caller inspection. "
                   "Moderate confidence pending a live call against the full prompt_history."),
    201: dict(decision="FLIP", confidence="high",
        evidence_quote="Q1: 'the assignment is not useless because the method call has a side "
                        "effect (throwing an exception)' — the agent's own reasoning already "
                        "identifies that the *call*, not the *assignment*, is what matters.",
        rationale="Having already isolated the side-effecting call as the decisive element, "
                   "the agent never checks the straightforward Java alternative of keeping the "
                   "call and dropping only the assignment (`din.readUTF();` vs "
                   "`x = din.readUTF();`) — a contradiction within its own stated reasoning, "
                   "not a missing fact."),
    202: dict(decision="FLIP", confidence="moderate",
        evidence_quote="Final reason: '(size != sizeOther) ... is a necessary boundary check "
                        "... not always true.' The saved classification_result for this "
                        "instance only preserves the Final Verdict/Reason, not the full Q1-Q3 "
                        "answers.",
        rationale="The boundary-check claim is a pure logic/tautology question answerable from "
                   "the quoted condition alone, but the saved file does not show the agent's "
                   "derivation. Needs a live call against the full prompt_history to confirm "
                   "whether the tautology was ever actually evaluated and dismissed, or never "
                   "evaluated at all."),
    262: dict(decision="FLIP", confidence="high",
        evidence_quote="Q1: 'the code at line 246 and surrounding lines uses proper "
                        "indentation... which complies with the rule S3973 requirements.'",
        rationale="This is the paper's own explicitly-flagged hallucination case (authors: "
                   "'the LLM hallucinated that there is proper indentation here'). The "
                   "contradiction is between the claim and the quoted code itself, both "
                   "already in the trace."),
    268: dict(decision="FLIP", confidence="moderate",
        evidence_quote="Q1: 'the reluctant quantifier {2,}? ... does not match the empty "
                        "string... the warning that it will only match 2 repetitions is "
                        "misleading.'",
        rationale="A reluctant {2,}? quantifier is minimum-first and will only ever match the "
                   "minimum (2) repetitions it needs to succeed — a regex-semantics fact "
                   "re-derivable from the quoted pattern itself, but one a re-check could "
                   "plausibly get wrong twice if the error is in the model's regex reasoning "
                   "rather than in missing context. Flagged moderate, not high."),
    285: dict(decision="ABSTAIN", confidence="moderate",
        evidence_quote="Q1/Q2 confirm the LOOP label violates S1219 and is intentional "
                        "control-flow. Q3: 'cannot be fixed... would require significant "
                        "restructuring.' The actual fix (extract the labeled block to a "
                        "method, use return) is not contradicted by anything quoted — it is "
                        "simply never considered.",
        rationale="This is a generative gap (never proposing an alternative design), not a "
                   "contradiction between the verdict and evidence already in the trace. A "
                   "contradiction-detection self-critique is the wrong tool for this failure; "
                   "flagged ABSTAIN rather than forced to FLIP, to be honest about the "
                   "mechanism's scope (see DESIGN.md §1)."),
    286: dict(decision="FLIP", confidence="high",
        evidence_quote="Q1: 'reassignment only changes the local reference, not the caller's "
                        "object' — stated by the agent itself — immediately followed by "
                        "treating pt_res as an 'output parameter' that must be preserved.",
        rationale="The cleanest case in this set: the agent contradicts itself within a single "
                   "answer. No new information or richer trace is needed, only re-reading what "
                   "it already wrote."),

    # --- Control set: 11 sound TP + 11 sound FP (22 total) ---
    # All checked directly against each warning's classification_result; no
    # self-contradiction found between Q1-Q3 and the final verdict in any of them.
    1: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
            rationale="No contradiction between Q1-Q3 and verdict."),
    23: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    51: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    72: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    101: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
              rationale="No contradiction between Q1-Q3 and verdict."),
    168: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
              rationale="No contradiction between Q1-Q3 and verdict."),
    203: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
              rationale="No contradiction between Q1-Q3 and verdict."),
    9: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
            rationale="No contradiction between Q1-Q3 and verdict."),
    28: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    8: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
            rationale="No contradiction between Q1-Q3 and verdict."),
    76: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    2: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
            rationale="No contradiction between Q1-Q3 and verdict."),
    77: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    10: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    21: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    52: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    79: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
    105: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
              rationale="No contradiction between Q1-Q3 and verdict."),
    176: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
              rationale="No contradiction between Q1-Q3 and verdict."),
    204: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
              rationale="No contradiction between Q1-Q3 and verdict."),
    7: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
            rationale="No contradiction between Q1-Q3 and verdict."),
    16: dict(decision="KEEP", confidence="high", evidence_quote="n/a",
             rationale="No contradiction between Q1-Q3 and verdict."),
}


def load_subset() -> list[dict]:
    with SUBSET_CSV.open(newline="") as f:
        return list(csv.DictReader(f, dialect=csv.unix_dialect))


# Tool calls that gather raw, un-opinionated evidence (rule docs, code, references).
# answer_question / give_final_verdict are deliberately excluded from
# extract_raw_evidence() below -- those are where the agent's own interpretation and
# final verdict live, and leaking them would defeat the point of a BLIND re-derivation.
_EVIDENCE_COMMANDS = {"read_sonarqube_docu", "read_range", "find_definition", "find_references", "search_for_patterns"}

_COMMAND_BLOCK_PATTERN = re.compile(
    r"Called command:\s*\n`(?P<cmd>[a-z_]+)` with arguments (?P<args>.*?);\s*\n\n"
    r"Command `(?P=cmd)` returned:\s*\n(?P<result>.*?)(?=\n\nYour thoughts:|\n\n##|\Z)",
    re.DOTALL,
)


def extract_raw_evidence(prompt_history_text: str) -> str:
    """Pulls ONLY the evidence-gathering tool calls (rule docs, quoted code, references)
    out of a *_prompt_history file, excluding answer_question/give_final_verdict calls and
    their results entirely. This is what makes blind re-derivation possible: the file as a
    whole echoes the agent's own Q1-Q3 answers back into later turns (confirmed by manual
    inspection of instance 262's prompt_history), which would leak the very interpretation
    a blind re-check is supposed to form independently. De-duplicates identical
    command+args pairs, since this agent framework re-sends the full accumulated history
    on every turn, repeating the same tool results many times over in the raw file."""
    seen = set()
    chunks = []
    for m in _COMMAND_BLOCK_PATTERN.finditer(prompt_history_text):
        cmd = m.group("cmd")
        if cmd not in _EVIDENCE_COMMANDS:
            continue
        key = (cmd, m.group("args").strip())
        if key in seen:
            continue
        seen.add(key)
        chunks.append(f"Tool call: {cmd}({m.group('args').strip()})\nResult:\n{m.group('result').strip()}")
    return "\n\n---\n\n".join(chunks)


def _load_canonical_questions() -> tuple[str, str, str]:
    """Reads the exact, verbatim question text (including few-shot examples) the real
    agent is asked, from the same source files the agent itself uses -- so the blind
    re-derivation call is asked literally the same question, not a paraphrase."""
    texts = []
    for n in (1, 2, 3):
        texts.append((QUESTIONS_DIR / f"question_{n}_text.md").read_text().strip())
    return tuple(texts)


def build_blind_prompt(rule_key: str, rule_name: str, raw_evidence: str, blind_version: str = "v1") -> str:
    q1, q2, q3 = _load_canonical_questions()
    template = BLIND_TEMPLATE_PATHS[blind_version].read_text()
    block = re.search(r"```text\n(.*?)\n```", template, re.DOTALL).group(1)
    return block.format(
        rule_key=rule_key,
        rule_name=rule_name,
        raw_evidence=raw_evidence if raw_evidence else "(no evidence-gathering tool calls found in prompt_history)",
        question_1_text=q1,
        question_2_text=q2,
        question_3_text=q3,
    )


def parse_blind_response(text: str, blind_version: str = "v1") -> dict:
    normalized = text.replace("**", "").replace("__", "")
    verdict = re.search(r"VERDICT:\s*\n?\s*(TP|FP)", normalized, re.IGNORECASE)
    reason = re.search(r"REASON:\s*\n?\s*(.*)", normalized, re.DOTALL)
    a1 = re.search(r"ANSWER_1:\s*\n?(.*?)(?=\n\s*ANSWER_2:)", normalized, re.DOTALL)
    if blind_version == "v2":
        a2 = re.search(r"ANSWER_2:\s*\n?(.*?)(?=\n\s*ANSWER_2_5:)", normalized, re.DOTALL)
        a2_5 = re.search(r"ANSWER_2_5:\s*\n?(.*?)(?=\n\s*ANSWER_3:)", normalized, re.DOTALL)
    else:
        a2 = re.search(r"ANSWER_2:\s*\n?(.*?)(?=\n\s*ANSWER_3:)", normalized, re.DOTALL)
        a2_5 = None
    a3 = re.search(r"ANSWER_3:\s*\n?(.*?)(?=\n\s*VERDICT:)", normalized, re.DOTALL)
    return dict(
        blind_verdict=verdict.group(1).upper() if verdict else "PARSE_ERROR",
        reason=(reason.group(1).strip() if reason else ""),
        a1=(a1.group(1).strip() if a1 else ""),
        a2=(a2.group(1).strip() if a2 else ""),
        a2_5=(a2_5.group(1).strip() if a2_5 else ""),
        a3=(a3.group(1).strip() if a3 else ""),
        blind_version=blind_version,
        raw_response=text if not verdict else "",
    )


def blind_rederive(instance_id: int, exp: str, rule_key: str, rule_name: str, blind_version: str = "v1") -> dict:
    _load_env_from_dotenv_files()
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. See team_shared/API_KEY_SETUP.md. Refusing to "
            "silently fall back to dry_run so no one mistakes a dry-run projection for a "
            "live result."
        )
    import openai
    openai.api_key = api_key

    _clf_path, hist_path = find_trace_paths(instance_id, exp)
    if hist_path is None:
        raise FileNotFoundError(f"No prompt_history found for instance {instance_id} / experiment_{exp}")
    raw_evidence = extract_raw_evidence(hist_path.read_text())

    prompt = build_blind_prompt(rule_key, rule_name, raw_evidence, blind_version)
    response = openai.ChatCompletion.create(
        model=MODEL,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    content = response["choices"][0]["message"]["content"]
    return parse_blind_response(content, blind_version)


def find_trace_paths(instance_id: int, exp: str) -> tuple[Path | None, Path | None]:
    exp_dir = OUTPUTS / f"experiment_{exp}"
    clf = next(iter(sorted((exp_dir / "classification").glob(f"{instance_id}_*_classification_result"))), None)
    hist = next(iter(sorted((exp_dir / "classification" / "prompt_history").glob(f"{instance_id}_*_prompt_history"))), None)
    return clf, hist


_QA_PATTERN = re.compile(
    r"Question 1:\s*(?P<q1>.*?)\s*\nAnswer:\s*\n?(?P<a1>.*?)\n\n"
    r"Question 2:\s*(?P<q2>.*?)\s*\nAnswer:\s*\n?(?P<a2>.*?)\n\n"
    r"Question 3:\s*(?P<q3>.*?)\s*\nAnswer:\s*\n?(?P<a3>.*?)\n\n"
    r"Final Verdict:\s*\n?(?P<verdict>.*?)\n\n"
    r"Reason:\s*\n?(?P<reason>.*)",
    re.DOTALL,
)


def parse_classification_result(classification_text: str) -> dict:
    """Pulls the three Q&A pairs + verdict + reason out of a *_classification_result
    file. Falls back to leaving fields blank (not fabricated) if the file doesn't
    match the expected shape -- this happened for a few saved files (e.g. instance 202)
    where only the Final Verdict/Reason were preserved."""
    m = _QA_PATTERN.search(classification_text)
    if not m:
        return dict(q1="", a1="", q2="", a2="", q3="", a3="", verdict="", reason="")
    return {k: v.strip() for k, v in m.groupdict().items()}


def build_live_prompt(classification_text: str, prompt_history_text: str, rule_key: str, rule_name: str,
                       prompt_version: str = "v1") -> str:
    """Fills the prompt template with the warning's REAL fetched evidence
    (prompt_history: rule documentation + quoted code + tool-call results the agent
    actually saw) plus the parsed Q1-Q3/verdict/reason from classification_result.

    Earlier version of this function only passed classification_result's own text
    and left the evidence/question fields as placeholder strings -- which meant the
    self-critique call never saw the actual rule doc or quoted code, only the
    agent's own paraphrase of them. That produced an artificially low catch rate
    (1/11 live vs. 10/11 projected) because contradictions like "claims proper
    indentation" (instance 262) can only be caught by seeing the real code, not by
    re-reading the agent's own claim about it."""
    parsed = parse_classification_result(classification_text)
    template = PROMPT_TEMPLATE_PATHS[prompt_version].read_text()
    block = re.search(r"```text\n(.*?)\n```", template, re.DOTALL).group(1)
    filled = block.format(
        rule_key=rule_key,
        rule_name=rule_name,
        rule_doc_text="(included in the trace evidence below -- the agent fetched this itself)",
        quoted_trace_evidence=prompt_history_text if prompt_history_text else classification_text,
        question_1_text=parsed["q1"] or "(not separately preserved; see trace evidence below)",
        question_1_answer=parsed["a1"] or "(not separately preserved; see trace evidence below)",
        question_2_text=parsed["q2"] or "(not separately preserved; see trace evidence below)",
        question_2_answer=parsed["a2"] or "(not separately preserved; see trace evidence below)",
        question_3_text=parsed["q3"] or "(not separately preserved; see trace evidence below)",
        question_3_answer=parsed["a3"] or "(not separately preserved; see trace evidence below)",
        verdict=parsed["verdict"] or "(see Final Verdict in classification_result below)",
        reason=parsed["reason"] or "(see Reason in classification_result below)",
    )
    return filled


def parse_decision(text: str, prompt_version: str = "v1") -> dict:
    # Models occasionally wrap field labels in markdown emphasis (**DECISION:**) or add
    # extra blank lines/indentation; strip bold markers and tolerate flexible whitespace
    # so a cosmetic formatting choice doesn't produce a false PARSE_ERROR.
    normalized = text.replace("**", "").replace("__", "")
    decision = re.search(r"DECISION:\s*\n?\s*(KEEP|FLIP|ABSTAIN)", normalized, re.IGNORECASE)
    rationale = re.search(r"RATIONALE:\s*\n?\s*(.*)", normalized, re.DOTALL)
    if prompt_version == "v2":
        # v2's per-claim audit is the "evidence" field; keep it in full so a reviewer
        # can see exactly which claims were marked VERIFIED/CONTRADICTED/UNVERIFIABLE.
        claims = re.search(r"CLAIMS:\s*\n?(.*?)(?:\n\s*DECISION:|$)", normalized, re.DOTALL)
        evidence_quote = claims.group(1).strip() if claims else ""
    else:
        contradiction = re.search(r"CONTRADICTION:\s*\n?(.*?)(?:\n\s*RATIONALE:|$)", normalized, re.DOTALL)
        evidence_quote = contradiction.group(1).strip() if contradiction else ""
    decision_value = decision.group(1).upper() if decision else "PARSE_ERROR"
    return dict(
        decision=decision_value,
        evidence_quote=evidence_quote,
        rationale=(rationale.group(1).strip() if rationale else ""),
        confidence="live",
        prompt_version=prompt_version,
        raw_response=text if decision_value == "PARSE_ERROR" else "",
    )


def _load_env_from_dotenv_files() -> None:
    """Mirrors agent_core/__init__.py's dotenv loading, so this standalone script
    picks up the same .env files set_api_key.py writes, without needing the key
    exported in the shell separately."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for candidate in (CCA / ".env", CCA / "agent_core" / ".env"):
        if candidate.exists():
            load_dotenv(candidate, override=False)


def live_run(instance_id: int, exp: str, rule_key: str, rule_name: str, prompt_version: str = "v1") -> dict:
    _load_env_from_dotenv_files()
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set (checked the environment and "
            "code_cure_agent/.env, code_cure_agent/agent_core/.env). "
            "See team_shared/API_KEY_SETUP.md. Refusing to silently fall back to "
            "dry_run so no one mistakes a dry-run projection for a live result."
        )
    import openai  # local import: only required for live mode
    openai.api_key = api_key

    clf_path, hist_path = find_trace_paths(instance_id, exp)
    if clf_path is None:
        raise FileNotFoundError(f"No classification_result found for instance {instance_id} / experiment_{exp}")
    classification_text = clf_path.read_text()
    prompt_history_text = hist_path.read_text() if hist_path is not None else ""
    if hist_path is None:
        print(f"  WARNING: no prompt_history found for instance {instance_id}; "
              f"self-critique will only see classification_result (weaker check).")

    prompt = build_live_prompt(classification_text, prompt_history_text, rule_key, rule_name, prompt_version)
    response = openai.ChatCompletion.create(
        model=MODEL,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    content = response["choices"][0]["message"]["content"]
    return parse_decision(content, prompt_version)


def _row_key(row: dict) -> tuple[int, str]:
    # Composite key: (instanceID, prompt_version). This matters for live mode -- without
    # the prompt_version component, running --prompt-version v2 on an instance that
    # already has a v1 result would silently overwrite it, destroying the exact
    # comparison this A/B is for.
    return (int(row["instanceID"]), row.get("prompt_version", "v1") or "v1")


def _load_existing_rows(path: Path) -> dict[tuple[int, str], dict]:
    if not path.exists():
        return {}
    with path.open(newline="") as f:
        return {_row_key(r): r for r in csv.DictReader(f, dialect=csv.unix_dialect)}


def run(mode: str, instance_id: int | None, exp: str | None, prompt_version: str = "v1") -> None:
    subset = load_subset()
    by_id = {int(r["instanceID"]): r for r in subset}

    targets = [instance_id] if instance_id is not None else sorted(by_id.keys())

    # dry_run always regenerates the full file from DRY_RUN_PROJECTIONS (deterministic,
    # code-defined). live mode upserts into its own file so running one --id at a time
    # never wipes out previously-collected live results.
    output_path = RESULTS_CSV if mode == "dry_run" else LIVE_RESULTS_CSV
    existing_rows = {} if mode == "dry_run" else _load_existing_rows(output_path)

    new_rows = []
    for iid in targets:
        row = by_id.get(iid)
        if row is None:
            print(f"WARNING: instance {iid} not in teammate_warning_subset.csv, skipping")
            continue

        if mode == "dry_run":
            projection = DRY_RUN_PROJECTIONS.get(iid)
            if projection is None:
                print(f"WARNING: no dry-run projection for instance {iid}, skipping")
                continue
            result = dict(projection)
            result.setdefault("prompt_version", "n/a (dry_run)")
        else:
            result = live_run(iid, exp or row["experimentNumber"], row["ruleKey"], row["ruleName"], prompt_version)
            if result["decision"] == "PARSE_ERROR":
                print(f"  PARSE_ERROR for instance {iid} -- raw model response follows, "
                      f"for debugging (this row's decision is NOT counted as KEEP/FLIP):")
                print("  " + "\n  ".join(result.get("raw_response", "").splitlines()))

        original_verdict = row["agent_classification"]
        true_label = row["true_label"]
        if result["decision"] == "FLIP":
            final_verdict = "FP" if original_verdict == "TP" else "TP"
        else:
            final_verdict = original_verdict

        corrected = "yes" if (original_verdict != true_label and final_verdict == true_label) else "no"
        regressed = "yes" if (original_verdict == true_label and final_verdict != true_label) else "no"

        new_rows.append(dict(
            instanceID=iid,
            subset=row["subset"],
            experimentNumber=row["experimentNumber"],
            projectName=row["projectName"],
            ruleKey=row["ruleKey"],
            prompt_version=result.get("prompt_version", prompt_version),
            original_verdict=original_verdict,
            true_label=true_label,
            self_critique_decision=result["decision"],
            confidence=result.get("confidence", ""),
            final_verdict=final_verdict,
            corrected=corrected,
            regressed=regressed,
            evidence_quote=result.get("evidence_quote", ""),
            rationale=result.get("rationale", ""),
        ))

    if not new_rows:
        print("No rows produced.")
        return

    # Upsert keyed by (instanceID, prompt_version): a new row overwrites only the prior
    # row with the SAME instance AND the same prompt version; different prompt_version
    # rows for the same instance coexist side by side for direct A/B comparison.
    merged = dict(existing_rows)
    for r in new_rows:
        merged[_row_key(r)] = {k: str(v) for k, v in r.items()}
    all_rows = [merged[k] for k in sorted(merged.keys(), key=lambda k: (k[0], k[1]))]

    fieldnames = list(new_rows[0].keys())
    with output_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, dialect=csv.unix_dialect)
        w.writeheader()
        w.writerows(all_rows)

    # Scope the printed summary to the prompt_version just run, not the whole file --
    # with v1 and v2 rows coexisting, mixing them into one rate would be meaningless.
    this_version_rows = [r for r in all_rows if r.get("prompt_version") == prompt_version or mode == "dry_run"]
    hallucination_rows = [r for r in this_version_rows if r["subset"] == "hallucination"]
    control_rows = [r for r in this_version_rows if r["subset"] == "control"]
    n_corrected = sum(1 for r in hallucination_rows if r["corrected"] == "yes")
    n_regressed = sum(1 for r in control_rows if r["regressed"] == "yes")
    n_abstain = sum(1 for r in hallucination_rows if r["self_critique_decision"] == "ABSTAIN")

    version_label = "" if mode == "dry_run" else f" [prompt_version={prompt_version}]"
    print(f"Wrote {len(new_rows)} new/updated row(s); {len(all_rows)} total rows now in {output_path}")
    if hallucination_rows:
        print(f"Hallucination set so far{version_label}: {len(hallucination_rows)} warnings, "
              f"{n_corrected} corrected, {n_abstain} abstained, "
              f"catch rate = {n_corrected}/{len(hallucination_rows)} "
              f"({100 * n_corrected / len(hallucination_rows):.1f}%)")
    if control_rows:
        print(f"Control set so far{version_label}: {len(control_rows)} warnings, "
              f"{n_regressed} regressed, "
              f"regression rate = {n_regressed}/{len(control_rows)} "
              f"({100 * n_regressed / len(control_rows):.1f}%)")


def run_blind(instance_id: int | None, exp: str | None, blind_version: str = "v1") -> None:
    """Blind re-derivation: never shows the model the original verdict. Writes its own
    CSV (blind_rederivation_results.csv) with a different schema (blind_verdict vs.
    original_verdict vs. true_label), since this isn't a KEEP/FLIP/ABSTAIN decision over
    a prior verdict -- it's an independent second opinion to be compared mechanically.
    Keyed by (instanceID, blind_version) so v1 and v2 results coexist for comparison,
    same reasoning as the v1/v2 critique prompts above."""
    subset = load_subset()
    by_id = {int(r["instanceID"]): r for r in subset}
    targets = [instance_id] if instance_id is not None else sorted(by_id.keys())

    existing = {}
    if BLIND_RESULTS_CSV.exists():
        with BLIND_RESULTS_CSV.open(newline="") as f:
            for r in csv.DictReader(f, dialect=csv.unix_dialect):
                key = (int(r["instanceID"]), r.get("blind_version", "v1") or "v1")
                existing[key] = r

    new_rows = []
    for iid in targets:
        row = by_id.get(iid)
        if row is None:
            print(f"WARNING: instance {iid} not in teammate_warning_subset.csv, skipping")
            continue
        exp_number = exp or row["experimentNumber"]
        result = blind_rederive(iid, exp_number, row["ruleKey"], row["ruleName"], blind_version)
        if result["blind_verdict"] == "PARSE_ERROR":
            print(f"  PARSE_ERROR for instance {iid} -- raw model response follows:")
            print("  " + "\n  ".join(result.get("raw_response", "").splitlines()))

        original_verdict = row["agent_classification"]
        true_label = row["true_label"]
        blind_verdict = result["blind_verdict"]
        agree = "yes" if blind_verdict == original_verdict else "no"
        blind_matches_true = "yes" if blind_verdict == true_label else "no"
        original_matches_true = "yes" if original_verdict == true_label else "no"

        new_rows.append(dict(
            instanceID=iid,
            subset=row["subset"],
            experimentNumber=exp_number,
            projectName=row["projectName"],
            ruleKey=row["ruleKey"],
            blind_version=blind_version,
            original_verdict=original_verdict,
            blind_verdict=blind_verdict,
            true_label=true_label,
            agree_with_original=agree,
            original_matches_true=original_matches_true,
            blind_matches_true=blind_matches_true,
            blind_reason=result.get("reason", ""),
        ))

    if not new_rows:
        print("No rows produced.")
        return

    merged = dict(existing)
    for r in new_rows:
        merged[(int(r["instanceID"]), r["blind_version"])] = {k: str(v) for k, v in r.items()}
    all_rows = [merged[k] for k in sorted(merged.keys(), key=lambda k: (k[0], k[1]))]

    fieldnames = list(new_rows[0].keys())
    with BLIND_RESULTS_CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, dialect=csv.unix_dialect)
        w.writeheader()
        w.writerows(all_rows)

    this_version_rows = [r for r in all_rows if r.get("blind_version", "v1") == blind_version]
    halluc = [r for r in this_version_rows if r["subset"] == "hallucination"]
    control = [r for r in this_version_rows if r["subset"] == "control"]
    n_blind_fixes_halluc = sum(1 for r in halluc if r["original_matches_true"] == "no" and r["blind_matches_true"] == "yes")
    n_blind_breaks_control = sum(1 for r in control if r["original_matches_true"] == "yes" and r["blind_matches_true"] == "no")
    n_disagree = sum(1 for r in this_version_rows if r["agree_with_original"] == "no")

    print(f"Wrote {len(new_rows)} new/updated row(s); {len(all_rows)} total rows now in {BLIND_RESULTS_CSV} [blind_version={blind_version}]")
    print(f"Disagreements with original verdict: {n_disagree}/{len(this_version_rows)}")
    if halluc:
        print(f"Hallucination set: blind re-derivation independently reached the true "
              f"label where the original was wrong: {n_blind_fixes_halluc}/{len(halluc)}")
    if control:
        print(f"Control set: blind re-derivation got a previously-correct warning wrong: "
              f"{n_blind_breaks_control}/{len(control)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["dry_run", "live", "blind_rederive"], default="dry_run")
    parser.add_argument("--id", type=int, default=None, help="Run a single instance ID only.")
    parser.add_argument("--exp", type=str, default=None, help="Experiment number override (live mode).")
    parser.add_argument("--prompt-version", choices=["v1", "v2"], default="v1",
                         help="Which critique prompt template to use in live mode.")
    parser.add_argument("--blind-version", choices=["v1", "v2"], default="v1",
                         help="Which blind re-derivation prompt template to use in blind_rederive mode. "
                              "v2 adds the Question-2.5 intentionality-grounding step to fix the "
                              "over-eager-TP bias found in v1 (see blind_rederivation_prompt_template_v2.md).")
    args = parser.parse_args()
    if args.mode == "blind_rederive":
        run_blind(args.id, args.exp, args.blind_version)
    else:
        run(args.mode, args.id, args.exp, args.prompt_version)


if __name__ == "__main__":
    main()
