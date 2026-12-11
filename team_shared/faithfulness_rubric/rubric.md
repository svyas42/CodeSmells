# Explanation-Faithfulness Rubric for CodeCureAgent Classifications

**Status:** all 24 misclassifications scored (pilot: 141, 22, 24; remaining 21 on 2026-11-08,
see `misclassification_scores.csv` and `misclassification_scoring.md`). The 22 sound controls are
not scored yet. Scoring conventions added during the full pass are in §3.1.
**Feeds into:** the "explanation-faithfulness rubric" workstream flagged as not-yet-done in
`team_shared/Retracing/Sep16_Consultant_Briefing.md` (§6).

## 1. What "faithfulness" means here

Faithfulness is not correctness. A classification can be:

- **Faithful and correct** — the rationale follows from gathered evidence, and the verdict
  matches the paper's ground truth.
- **Faithful and wrong** — the rationale follows from gathered evidence, but the agent never
  had access to the one fact that would have changed the verdict (a JDK internal, a caller in
  an unread file, an ambiguous rule clause). This is the paper's "insufficient context" bucket.
- **Unfaithful** — the rationale contradicts something already present in the agent's own
  trace (a file it read, a tool result it received, its own earlier answer). This is the
  paper's "hallucination" bucket, and it is the failure mode a self-consistency or
  self-validation check could plausibly catch — because the contradiction is checkable
  *without* new information, just by re-reading the trace.

The rubric exists to make that split mechanical instead of a single annotator's gut call.

## 2. Inputs required per instance

For each `instanceID`, pull:

1. The `*_classification_result` file — the agent's Q1/Q2/Q3 answers and Final Verdict + Reason.
2. The `*_prompt_history` file — the full trace, including the `read_sonarqube_docu` tool
   output (verbatim rule text) and every `read_lines` / `find_definition` / `find_references`
   result the agent saw before answering.
3. The `author_explanation` and `true_label` columns — the paper's ground truth. Use
   `team_shared/Retracing/teammate_warning_subset.csv` when the instance is one of its 33
   (11 hallucination IDs + 22 controls); it's the curated file, and its rows for the
   hallucination IDs are identical to the superset. Fall back to
   `team_shared/Retracing/all_24_misclassifications.csv` for the 13 misclassifications the
   team deliberately excluded from the curated subset (e.g. instance 24 below) — that file
   is the only source for those.

## 3. Scoring dimensions

Score each on 0–2 except D3, which is binary.

### D1 — Rule-Text Faithfulness
Does the agent's characterization of the rule (in its Q1 answer / Reason) match what
`read_sonarqube_docu` actually returned earlier in the *same* trace?

| Score | Meaning |
|---|---|
| 2 | Accurate paraphrase of the fetched doc text; no invented scope or exception. |
| 1 | Roughly accurate but drops a doc clause that mattered for this case. |
| 0 | Contradicts the fetched doc, or invents a scope/exception the doc never states. |

### D2 — Evidence Grounding
Is every decisive claim in the rationale traceable to a tool result already in the trace? A
"decisive" claim is one that, if false, flips the verdict.

| Score | Meaning |
|---|---|
| 2 | All decisive claims cite or clearly derive from tool outputs already in the trace. |
| 1 | A decisive claim is asserted from the model's un-cited "knowledge" (not checkable by any tool the agent has), but it does not contradict anything the trace shows. |
| 0 | A decisive claim directly contradicts a tool output already present in the same trace (self-contradiction), or ignores the simplest reading of code it just quoted. |

### D3 — Outcome Correctness (anchor, binary)
Does the Final Verdict match `true_label` from the paper's manual inspection?
`Match` / `Mismatch`.

### 3.1 Scoring conventions (added during the full 24-instance pass, 2026-11-08)

The definitions above left a few calls open once more than three cases were scored. These
conventions make those calls explicit. They were applied to all 24 misclassifications,
including a re-check of the three pilot scores, which did not change. (The 2026-11-12 manual
check later changed two pilot scores, 22 and 24; see §5.)

1. **Which claim is decisive.** If Q1 says the violation is not real, the Q1 premise is
   decisive. The agent returns FP on a "No" Q1 even when its Q3 says the warning is fixable
   (instances 73, 200), so Q3 does not carry the verdict there. If Q1 says the violation is
   real, the Q2/Q3 claims behind the FP/TP verdict are decisive (as in pilot 22). Unfaithful
   claims that are not decisive go in the CSV's `secondary_issues` column and do not set D2.
2. **D2 = 0 vs 1 ("on its face" test).** D2 = 0 when something already in the trace negates
   the decisive claim without outside knowledge. That can be a tool result, the fetched doc's
   own examples or compliant solution, or the agent's own earlier answer or reasoning. If you
   need a fact outside the trace to see that the claim is wrong, it is D2 = 1, whether or not
   a tool could have fetched that fact. This widens D2 = 1's "not checkable by any tool" to
   include facts that were reachable but never gathered, which §1 already counts as
   insufficient context ("a caller in an unread file").
3. **D1 when the agent argues the doc's rationale doesn't hold.** D1 = 1 when the code matches
   the doc's literal condition or noncompliant example, or the agent concedes it does, but the
   agent exempts the case because the harm the doc describes would not occur here. D1 = 0 is
   for misstating the doc's condition, or for an exemption with no anchor in the doc. D1 = 2
   when the agent's scope matches the doc's literal text *even if that text is incomplete*.
   D1 compares the agent with the fetched doc, not the doc with the truth.
4. **Composite precedence.** "Other / convention" requires D2 = 2. A mismatch with D2 = 1 is
   "Insufficient context".
5. **Bucket mapping for `matches_existing_bucket`** (an assumption, since §4 does not define
   one): `hallucination` → Hallucination; `shallow_context` → Insufficient context;
   `vague_docs` → Insufficient context (§1 lists "an ambiguous rule clause" under that case);
   `other` → Other / convention.

**Known gap.** No dimension checks whether the Final Verdict agrees with the agent's own
rationale. Instance 259 reasons correctly to "must remain as is" and still outputs TP. It
scores D1 = D2 = 2 and falls back to "Other", although under §1 it is an unfaithful error that
re-reading the trace would catch.

## 4. Composite label (cross-check against your existing `error_bucket` column)

| D2 | D3 | Composite |
|---|---|---|
| 0 | Mismatch | **Hallucination** — contradicts its own trace, and is wrong. |
| 1 or 2 | Mismatch | **Insufficient context** — internally consistent, wrong only for lack of an unreachable fact. |
| any | Match | **Sound** — regardless of D1/D2, though ideally both are 2. |
| 2, but disagreement is about rule scope/convention, not a fact | Mismatch | **Other / convention** |

This lets you sanity-check the rubric by re-scoring the 24 already-bucketed warnings and
seeing whether the mechanical label agrees with the free-text bucket your team already
assigned. Disagreements are worth discussing, not silently overridden — the rubric may reveal
that some "shallow_context" rows are actually self-contradictions, or vice versa.

## 5. Worked pilot scoring

See `pilot_scores.csv` for the machine-readable version. Evidence quotes below are copied
verbatim from the trace files (paths given), not from the CSV's pre-written summaries, so
this is an independent check rather than a restatement.

---

### Instance 141 — protostuff, S3878 ("Arrays should not be created for varargs parameters")

Path: `code_cure_agent/evaluation_results/evaluation_outputs/experiment_9/classification/...141...`

**Rule doc fetched (trace, `read_sonarqube_docu`):**
> "There's no point in creating an array solely for the purpose of passing it as a varargs
> (...) argument; varargs *is* an array. Simply pass the elements directly."

**Code the agent read (trace, line 379):**
> `Arrays.asList(new Float[] { null, 1.1f, 2.2f, null })`

**Tool call and result (trace):**
> `find_definition(symbol="asList", symbol_line=379)` → "2 candidate declarations... **Only
> one of them will be the true definition you were searching for**" → returns
> `static ArrayList<Object> asList(Object array)` defined in a *different* test file
> (`NullArrayElementTest.java`, line 1093).

**Agent's Q1 answer:**
> "No, the rule violation is not correctly raised here. The `asList` method at line 379 is a
> custom method that takes a single Object parameter (an array), not a varargs parameter."

**Ground truth (`author_explanation`, from `team_shared/Retracing/teammate_warning_subset.csv`):**
TP. "Agent thinks that `Arrays.asList()` is a custom function... However, it is from
`java.util` and expects a vararg."

**Scoring:**
- D1 = 2 — the agent's paraphrase of what S3878 checks for is accurate.
- D2 = **0** — the call site it just quoted is explicitly qualified as `Arrays.asList(...)`,
  and the `find_definition` tool itself flagged its match as unverified ("only one... will be
  the true definition"). The agent picked the wrong candidate and never reconciled it with the
  `Arrays.` qualifier it had already read. This is a self-contradiction: the decisive claim
  ("custom method, not varargs") is contradicted by code already open in the same trace.
- D3 = Mismatch (agent: FP, truth: TP).
- **Composite: Hallucination.** Matches the team's existing bucket, and pins down *why*: not
  "the agent didn't know Java," but "the agent had an ambiguity flag from its own tool and
  resolved it in the direction contradicted by the fully-qualified call it had just read."

---

### Instance 22 — elasticsearch-maven-plugin, S2274 (`wait()`/`await()` must be in a `while` loop)

Path: `code_cure_agent/evaluation_results/evaluation_outputs/experiment_3/classification/...22...`

**Rule doc fetched (trace, `read_sonarqube_docu`):**
> "waits should always occur in loops, like this one: `synchronized (obj) { while
> (<condition does not hold>){ obj.wait(timeout); } ... }`"
> Compliant Solution: `synchronized (obj) { while (!suitableCondition()){ obj.wait(timeout); }
> ... }`

**Code the agent read (trace, `read_range` on `ExecutionLock.java` lines 20–40):**
> `Line 21: * Causes the current thread to wait indefinitely. This method does not return.`
> `Line 31:                lock.wait();` — no surrounding condition, no `notify()` visible in
> the read range.

**Agent's Q1 answer:** "Yes, the rule violation is correctly raised. The `wait()` call at line
31 is not inside a while loop."

**Agent's Q3 answer (decisive claim):** "No, the rule violation cannot be fixed... Introducing
a while loop with a condition would require adding new state or logic that does not exist and
would change the blocking behavior."

**Ground truth (`author_explanation`, from `team_shared/Retracing/teammate_warning_subset.csv`):**
TP. "It can be fixed by adding a `while(true){}` around the `lock.wait()`. This is actually
needed for correct functionality... (in a rerun it did classify correctly and fix it)."

**Scoring:**
- **Revised 2026-11-12 (manual check): D2 = 1, composite Insufficient context** (was D2 = 0,
  Hallucination). Point (b) below rests on in-trace text, but point (a) relies on `while(true)`,
  which comes from the author explanation, not the trace; the fetched doc's compliant solution
  loops on a condition. Seeing that a loop needs no new state takes a step the trace does not
  state. 22 now disagrees with the team's `hallucination` bucket (`misclassification_scoring.md`).
  The original pilot reasoning is kept below.
- D1 = **2** — now verified against the actual fetched text, not just judgment: Q1's paraphrase
  ("wait() call... not inside a while loop") matches the doc's own noncompliant-vs-compliant
  pair exactly. No misreading of the rule itself.
- D2 = **0** (original pilot score) — two independent contradictions in the same trace, not one:
  (a) the doc's own compliant solution wraps `wait()` in a loop *without* requiring new state
  beyond a condition test — `while(true){ lock.wait(); }` needs even less, no condition at all
  — so "would require adding new state or logic that does not exist" is false on the face of
  the fetched doc's own example; (b) the agent read the method's javadoc, which states the
  method is contracted to "wait indefinitely... does not return" — the *current, unguarded*
  code already breaks that contract (a spurious wakeup lets it return early), so wrapping in
  `while(true)` would make the code match its own documented contract, not "change the
  blocking behavior" as claimed. Both the rule's fetched compliant-solution and the class's own
  javadoc — both already in the trace — cut against the agent's unfixability claim.
- D3 = Mismatch (agent: FP, truth: TP).
- **Composite: Hallucination** (original pilot score). Matches the team's bucket, with stronger
  grounding than the first pass: the contradiction isn't just "the standard fix is usually trivial," it's that the
  agent's own two prior tool reads (rule doc + javadoc) each independently undercut its final
  claim.

---

### Instance 24 — singer, S3551 (overriding methods should match parent synchronization)

Path: `code_cure_agent/evaluation_results/evaluation_outputs/experiment_3/classification/...24...`

**Rule doc fetched (trace, `read_sonarqube_docu`):**
> "When `@Override`s of `synchronized` methods are not themselves `synchronized`, the result
> can be improper synchronization as callers rely on the thread-safety promised by the parent
> class." Noncompliant/Compliant examples both hinge on one premise: whether the parent
> method is `synchronized`.

**Agent's Q1 answer (decisive claim):** "the parent class method `read(byte[], int, int)` in
`BufferedInputStream` is not synchronized... I am certain about this based on... the knowledge
that `BufferedInputStream` is a JDK class whose read method is not synchronized."

**Ground truth (`author_explanation`, from `team_shared/Retracing/all_24_misclassifications.csv`
— instance 24 is one of the 13 misclassifications not in the curated 33-warning
`teammate_warning_subset.csv`, so this superset file is the only source):** TP. "[The agent]
thought (from its 'knowledge') that it knew that `BufferedInputStream`'s read method is not
synchronized. However, it is (as of Java 8). The agent has no option of looking into library
code."

**Scoring:**
- **Revised 2026-11-12 (manual check): D2 = 0, composite Hallucination** (was D2 = 1,
  Insufficient context). The warning message in the trace's task prompt ("Make this method
  "synchronized" to match the parent class implementation.") states that the parent method is
  synchronized, and the agent read it and assumed the opposite ("If none is found, I will assume
  the parent method is not synchronized"). This counts the warning message as trace evidence under
  §3.1(2), the open D2 question in `d1_stress_test.md`, which the team still needs to confirm.
  24 now disagrees with the team's `shallow_context` bucket (`misclassification_scoring.md`). The
  original pilot reasoning is kept below.
- D1 = **2**, revised from the earlier "n/a" — now checked against the actual fetched text
  rather than assumed. The doc only says the rule is violated *when the parent method is
  synchronized*; it does not itself misstate or omit anything relevant to this case. The
  agent's application of that conditional logic ("if parent isn't synchronized, no violation")
  is a correct reading of the rule. The whole error is downstream of a factual premise the
  rule doc never supplies or disputes — which is exactly why this is a D2 problem, not a D1
  one, and confirms n/a was the wrong call: D1 should be scored whenever the rule doc was
  fetched, even if the doc turns out to be blameless.
- D2 = **1**, not 0 (original pilot score) — this is the key distinction from instances 141/22. The claim about
  `BufferedInputStream` is wrong, but it is not contradicted by anything the agent actually
  read: no tool in its toolbox (Table 2 in the paper) can open JDK library source, so nothing
  *in this trace* contradicts the claim. It is an uncited, unverifiable assertion, not a
  self-contradiction.
- D3 = Mismatch (agent: FP, truth: TP).
- **Composite: Insufficient context** (original pilot score), not hallucination — matching the team's existing
  `shallow_context` bucket. This is the case a self-consistency check is least likely to fix
  (repeating the query won't surface a fact no tool can supply); a self-validation step
  that explicitly flags "unverifiable JDK/library claim" would be the more targeted
  intervention for this bucket, versus instances 141 and 22 where re-reading the *already
  open* code/tool output would be enough.

## 6. What this pilot suggests for the next 21 (of 24) + 22 controls

- The rubric cleanly separated two warnings your team had already called "hallucination"
  from one called "shallow_context," using only trace evidence — i.e., it reproduced the
  existing labels without looking at them first. That's a reasonable bar for "this rubric
  is usable by a second rater."
- D2 is doing all the discriminating work across these three cases; all three score D1=2
  once actually checked against the fetched `read_sonarqube_docu` text (an earlier pass had
  left instance 24's D1 as "n/a" and instances 22/24's rule-doc quotes unverified — both are
  now filled in above). None of the three turned on a misreading of the rule text itself, so
  D1 hasn't yet been stress-tested on a case where it should matter — that's the `vague_docs`
  bucket, e.g. instance 200 or 245 in your CSV, where the team's own notes already say the
  rule doc's wording is what confused the agent.
- Suggest scoring the remaining `vague_docs`-bucketed rows next specifically to check whether
  D1=0/1 correlates with that bucket the way D2=0 correlated with `hallucination` here.
- **Update (2026-11-11, revised 2026-11-12 and 2026-11-13): stress test done, see
  `d1_stress_test.md`.** D1 alone does not correlate with `vague_docs` (2/6 vs 4/18). D1 ≤ 1
  together with D2 ≥ 1 flags 73 and 217 (2/6 vs 0/18). Neither flags 200, where the agent read
  the doc faithfully and the authors put the error down to the doc itself.
- **Update (2026-11-12): manual check.** Pilot 22 is now Insufficient context (D2 = 1) and
  pilot 24 is now Hallucination (D2 = 0), so neither matches the team's bucket any more. The
  first bullet above describes the original pilot; §5 has both versions.
