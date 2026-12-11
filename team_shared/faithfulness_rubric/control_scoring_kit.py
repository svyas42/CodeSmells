"""Helpers for scoring the 22 sound controls by hand (Person C, task 2).

This script does not score anything. It only pulls the material a scorer needs out of
each trace and checks quotes afterwards; D1 and D2 are judged by a person.

    python3 team_shared/faithfulness_rubric/control_scoring_kit.py worksheets
        Writes one read-only worksheet per control to control_worksheets/<ID>_<rule>.md:
        the flagged warning, the agent's Q1-Q3 answers and verdict (verbatim), the rule doc
        exactly as the agent fetched it, and every step in the trace's final block in full
        (the agent's thoughts, the command and the tool output), grouped by the answer it
        leads up to, with its line number in the *_prompt_history file.

    python3 team_shared/faithfulness_rubric/control_scoring_kit.py verify [scores.csv]
        Checks that every non-empty `decisive_claim_quote` in the scores CSV (default:
        control_scores_manual_scoring.csv) appears verbatim in that instance's *_classification_result or
        *_prompt_history file, and that D1/D2 are filled in with 0, 1 or 2.

Run from the repository root. Paths come from team_shared/Retracing/teammate_warning_subset.csv
(rubric.md §2), falling back to all_24_misclassifications.csv for the 13 IDs not in the subset.
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUBSET = "team_shared/Retracing/teammate_warning_subset.csv"
SUPERSET = "team_shared/Retracing/all_24_misclassifications.csv"
OUT_DIR = os.path.join(HERE, "control_worksheets")
DEFAULT_SCORES = os.path.join(HERE, "control_scores_manual_scoring.csv")
CHAT_MARKER = "============== ChatSequence =============="


def load_rows():
    rows = {r["instanceID"]: r for r in csv.DictReader(open(SUPERSET, newline=""))}
    rows.update({r["instanceID"]: r for r in csv.DictReader(open(SUBSET, newline=""))})
    return rows


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def split_answers(result_text):
    """Q1-Q3 answers, Final Verdict and Reason from a *_classification_result file.
    Some files skip Q2/Q3 (e.g. 77 goes straight from Q1 to the verdict)."""
    heads = list(re.finditer(r"(?m)^(Question (\d):.*|Final Verdict:|Reason:)\s*$", result_text))
    parts = {}
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(result_text)
        body = result_text[h.end():end].strip()
        body = re.sub(r"^Answer:\s*", "", body)
        key = f"Q{h.group(2)}" if h.group(2) else h.group(1).rstrip(":")
        parts[key] = body.strip()
    return parts


def decisive_pointer(answers):
    """rubric.md §3.1(1), applied mechanically to the first word of the Q1 answer."""
    q1 = answers.get("Q1", "")
    if q1.startswith("No"):
        return "Q1 starts with \"No\", so the Q1 premise is the decisive claim (§3.1(1))."
    if q1.startswith("Yes"):
        return "Q1 starts with \"Yes\", so the Q2/Q3 claims behind the verdict are decisive (§3.1(1))."
    return "Q1 does not start with Yes/No; decide the decisive claim by reading it (§3.1(1))."


def final_block(trace):
    start = trace.rfind(CHAT_MARKER)
    return start, trace[start:]


def steps(trace):
    """One dict per step in the final block: number, command, arguments, the agent's
    thoughts, the full tool output, and trace line numbers for the step and its output.
    `leads_to` names the answer the step comes before (evidence carries forward, so a later
    answer can still rely on it)."""
    start, block = final_block(trace)
    found = []
    for m in re.finditer(r"(?m)^### Step (\d+)\s*$", block):
        nxt = re.search(r"(?m)^(### Step \d+|## )", block[m.end():])
        body = block[m.end(): m.end() + nxt.start()] if nxt else block[m.end():]
        thoughts = re.search(r"Your thoughts:\s*\n(.*?)\n\s*Called command:", body, re.S)
        cmd = re.search(r"`([a-z_]+)` with arguments (.*?);\s*$", body, re.M)
        ret = re.search(r"Command `[a-z_]+` returned:\s*\n", body)
        output = re.sub(r"\n{3,}", "\n\n", body[ret.end():]).strip() if ret else ""
        found.append({
            "num": m.group(1),
            "cmd": cmd.group(1) if cmd else "(no command parsed)",
            "args": cmd.group(2) if cmd else "",
            "thoughts": " ".join(thoughts.group(1).split()) if thoughts else "",
            "output": output,
            "first": output.split("\n", 1)[0].strip(),
            "line": line_of(trace, start + m.start()),
            "output_line": line_of(trace, start + m.end() + ret.end()) if ret else None,
        })
    # Label each step by the next answer it leads up to.
    answered = None
    for s in reversed(found):
        if s["cmd"] == "answer_question":
            q = re.search(r"answer to question (\d)", s["output"])
            answered = f"Q{q.group(1)}" if q else "an answer"
            s["leads_to"] = f"{answered} answer"
        else:
            s["leads_to"] = f"before the {answered} answer" if answered else "after the last answer"
    return found


def fence(text):
    """A backtick fence longer than any backtick run inside `text`."""
    longest = max((len(r) for r in re.findall(r"`+", text)), default=0)
    return "`" * max(4, longest + 1)


def fetched_docs(trace):
    """Every read_sonarqube_docu output in the final block, with its starting line."""
    start, block = final_block(trace)
    docs = []
    for m in re.finditer(r"Command `read_sonarqube_docu` returned:\s*\n", block):
        end = re.search(r"(?m)^(### Step \d+|## Answered Questions|## Give a final verdict)", block[m.end():])
        text = block[m.end(): m.end() + end.start()] if end else block[m.end():]
        docs.append((line_of(trace, start + m.end()), text.strip()))
    return docs


def section(block, start, end):
    i = block.find(start)
    if i < 0:
        return ""
    j = block.find(end, i + len(start))
    return block[i + len(start): j if j > 0 else None].strip()


def md_cell(text, limit=160):
    text = " ".join(text.split()).replace("|", "\\|")
    return text if len(text) <= limit else text[:limit] + " …"


def rel(path):
    return os.path.relpath(os.path.abspath(path), OUT_DIR)


def worksheet(r):
    trace = read(r["prompt_history_path"])
    result = read(r["classification_result_path"])
    answers = split_answers(result)
    block_start, block = final_block(trace)
    group = "sound-TP" if r["true_label"] == "TP" else "sound-FP"

    out = [
        f"# Control {r['instanceID']}: {r['projectName']}, {r['ruleKey']}",
        "",
        "Reading material only. Record scores in `control_scores_manual_scoring.csv`. Generated by",
        "`control_scoring_kit.py`; re-run it rather than editing this file.",
        "",
        f"- **Rule:** {r['ruleName']}",
        f"- **Group:** {group} (agent {r['agent_classification']}, true label {r['true_label']})",
        f"- **D3:** Match (`classification_correct` = {r['classification_correct']})",
        f"- **Author explanation:** {r['author_explanation'] or '(none in the CSV)'}",
        f"- **Result file:** [{os.path.basename(r['classification_result_path'])}]"
        f"({rel(r['classification_result_path'])})",
        f"- **Full trace:** [{os.path.basename(r['prompt_history_path'])}]({rel(r['prompt_history_path'])})."
        f" The final block starts at [line {line_of(trace, block_start)}]"
        f"({rel(r['prompt_history_path'])}#L{line_of(trace, block_start)}); earlier blocks repeat"
        " the same steps, so use the final one.",
        "",
        "## The flagged warning",
        "",
        "````text",
        section(block, "## Your potential rule violation to classify", "## Agent History"),
        "````",
        "",
        "## Agent's answers (verbatim from the result file)",
        "",
    ]
    for key in ("Q1", "Q2", "Q3", "Final Verdict", "Reason"):
        out += [f"**{key}:**", "", "````text", answers.get(key, "(not present in the result file)"), "````", ""]
    out += [f"**Decisive claim pointer:** {decisive_pointer(answers)} This is a mechanical"
            " reading of the first word of Q1; confirm it before scoring.", ""]

    docs = fetched_docs(trace)
    out += ["## Rule doc as the agent fetched it (verbatim)", ""]
    if not docs:
        out += ["`read_sonarqube_docu` was not called in the final block.", ""]
    for line, text in docs:
        out += [f"Trace [line {line}]({rel(r['prompt_history_path'])}#L{line}):", "", "````text", text, "````", ""]

    trace_link = rel(r["prompt_history_path"])
    all_steps = steps(trace)
    out += [
        "## Steps in the final block (overview)",
        "",
        "The `answer_question` rows divide the steps: the steps above an answer are what the agent",
        "had gathered when it gave that answer. Evidence carries forward, so a later answer can rely on",
        "any earlier step. Every step is shown in full under \"Step details\" below, so you do not need",
        "to open the trace.",
        "",
        "A `search_for_patterns` call whose `include` is a specific path has returned nothing in every",
        "case checked so far, even for text the agent had already read (`misclassification_scoring.md`,",
        "finding 2), so treat its empty results with care.",
        "",
        "| Step | Leads up to | Command | Arguments | First line returned | Trace line |",
        "|---|---|---|---|---|---|",
    ]
    for s in all_steps:
        out.append(f"| {s['num']} | {s['leads_to']} | `{s['cmd']}` | {md_cell(s['args'])} |"
                   f" {md_cell(s['first'], 90)} | [{s['line']}]({trace_link}#L{s['line']}) |")
    out += [
        "",
        "## Step details (verbatim from the final block)",
        "",
        "In each step, the agent wrote its thoughts *before* that step's command ran, so the thoughts",
        "reflect what it had seen in the earlier steps. The thoughts in an `answer_question` step are",
        "usually where it says what the answer rests on.",
        "",
    ]

    group = None
    for s in all_steps:
        heading = (f"Steps leading up to the {s['leads_to'][len('before the '):]}"
                   if s["leads_to"].startswith("before the ") else None)
        if s["cmd"] != "answer_question" and heading and heading != group:
            group = heading
            out += [f"### {heading}", ""]
        elif s["cmd"] != "answer_question" and not heading and group != "after":
            group = "after"
            out += ["### Steps after the last answer", ""]
        if s["cmd"] == "answer_question" and group != f"Steps leading up to the {s['leads_to']}":
            out += [f"### Steps leading up to the {s['leads_to']}", "",
                    "No new steps: the agent answered straight after its previous answer.", ""]
        title = f"Step {s['num']}: `{s['cmd']}`"
        if s["cmd"] == "answer_question":
            title += f" ({s['leads_to']})"
        out += [f"#### {title}", "", f"Starts at trace [line {s['line']}]({trace_link}#L{s['line']}).", ""]
        if s["thoughts"]:
            out += ["**Agent's thoughts:**", "", "> " + s["thoughts"], ""]
        if s["cmd"] == "answer_question":
            ans = re.sub(r"^`answer`:\s*`?|`$", "", s["args"].strip())
            out += ["**Answer given:**", "", "> " + ans, ""]
            group = None
            continue
        out += [f"**Arguments:** {s['args'] or '(none)'}", ""]
        if s["cmd"] == "read_sonarqube_docu":
            out += ["**Returned:** the rule doc, shown in full in the section above.", ""]
            continue
        f = fence(s["output"])
        where = (f" (output starts at trace [line {s['output_line']}]({trace_link}#L{s['output_line']}))"
                 if s["output_line"] else "")
        out += [f"**Returned**{where}:", "", f + "text", s["output"] or "(empty)", f, ""]
    return "\n".join(out)


def make_worksheets():
    rows = [r for r in load_rows().values() if r.get("subset") == "control"]
    rows.sort(key=lambda r: (r["true_label"] != "TP", int(r["instanceID"])))
    os.makedirs(OUT_DIR, exist_ok=True)
    for r in rows:
        name = f"{int(r['instanceID']):03d}_{r['ruleKey']}.md"
        with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
            f.write(worksheet(r))
    print(f"Wrote {len(rows)} worksheets to {os.path.relpath(OUT_DIR)}")


def verify(scores_path):
    rows = load_rows()
    problems, checked, unscored = [], 0, []
    for s in csv.DictReader(open(scores_path, newline="")):
        iid = s["instanceID"]
        r = rows[iid]
        if not s.get("D1_rule_faithfulness") and not s.get("D2_evidence_grounding"):
            unscored.append(iid)
            continue
        for col in ("D1_rule_faithfulness", "D2_evidence_grounding"):
            if s.get(col, "") not in {"0", "1", "2"}:
                problems.append(f"{iid}: {col} is {s.get(col)!r}, expected 0, 1 or 2")
        quote = s.get("decisive_claim_quote", "").strip()
        if not quote:
            problems.append(f"{iid}: decisive_claim_quote is empty")
            continue
        sources = read(r["classification_result_path"]) + read(r["prompt_history_path"])
        checked += 1
        if quote not in sources and " ".join(quote.split()) not in " ".join(sources.split()):
            problems.append(f"{iid}: decisive_claim_quote not found verbatim in its trace files")
    print(f"Quotes checked: {checked}. Not yet scored: {len(unscored)}"
          + (f" ({', '.join(unscored)})" if unscored else ""))
    for p in problems:
        print("PROBLEM", p)
    if not problems:
        print("No problems found.")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in {"worksheets", "verify"}:
        print(__doc__)
        sys.exit(2)
    if sys.argv[1] == "worksheets":
        make_worksheets()
    else:
        sys.exit(verify(sys.argv[2] if len(sys.argv) > 2 else DEFAULT_SCORES))
