# Person C: Explanation-Faithfulness Rubric: Work Summary

**Owner:** Sachi Vyas
**Folder:** `team_shared/faithfulness_rubric/`

This is the single write-up for Person C's work (RQ3). It covers every Person C task from
`team_shared/REMAINING_TASKS.md`: what was done for each, how, why, and what we found.
`REMAINING_TASKS.md` was removed from the repo on 2026-11-17 (commit `6debc1289`); the task wording
quoted below is from its last version in git history.

**RQ3, as presented** in the final presentation (`CodeCureAgent_Trust_Final_Presentation.pptx`,
slide 5; the deck is not in the repo): "A rubric: does the rationale match the evidence the agent
actually gathered?" Slide 6 lists its metrics as "D1 rule fidelity · D2 evidence grounding · D3
correctness → composite label".

**Contents**
1. Starting point
2. The rubric
3. How the work was done
4. Evaluation set
5. Task 1: Score the remaining 21 of the 24 misclassifications
6. Task 2: Score all 22 sound controls
7. Task 3: Stress-test D1 on the `vague_docs` bucket
8. Task 4: Cross-check the composite label against `error_bucket`
9. Task 5: RQ3 results
10. Manual-check decisions
11. How the results were presented
12. Files and how to re-check them
13. Open items
14. Sources

---

## 1. Starting point

The rubric (`rubric.md`), a pilot on 3 instances (141, 22, 24) and `pilot_scores.csv` were
committed on 2026-09-15 (commit `ea60005cd`). As of Nov 2, `REMAINING_TASKS.md` said: "Rubric
design is done and piloted on 3 instances (141, 22, 24). Scaling it up is the main remaining
work". In the pilot, the rubric's labels matched the team's existing buckets for all three (141
and 22 Hallucination, 24 Insufficient context). The 2026-11-12 manual check later changed 22 and
24 (section 10).

---

## 2. The rubric

**What "faithfulness" means** (`rubric.md` §1). Faithfulness is not correctness. A classification
can be:
- **faithful and correct**;
- **faithful and wrong**, when the agent "never had access to the one fact that would have changed
  the verdict" (the paper's insufficient-context case);
- **unfaithful**, when "the rationale contradicts something already present in the agent's own
  trace" (the paper's hallucination case). §1 notes this is the failure a self-consistency or
  self-validation check could catch, because the contradiction can be found by re-reading the
  trace.

**Scores** (`rubric.md` §3):

| Score | Question | Values |
|---|---|---|
| D1, rule-text faithfulness ("rule fidelity" on slide 6) | Does the agent's description of the rule (in its Q1 answer / Reason) match the rule doc it fetched (`read_sonarqube_docu`) in the same trace? 2: accurate, no invented scope or exception. 1: roughly accurate, but drops a doc clause that mattered. 0: contradicts the doc, or invents a scope or exception the doc never states. | 0–2 |
| D2, evidence grounding | Is each decisive claim (one that would flip the verdict if false) backed by the trace? 2: it comes from tool outputs in the trace. 1: it rests on knowledge from outside the trace, and nothing in the trace contradicts it. 0: it contradicts a tool output in the trace, or ignores the simplest reading of code the agent just quoted. | 0–2 |
| D3, outcome correctness | Does the verdict match the authors' `true_label`? | Match / Mismatch |

**Composite label** (§4):
- D2 = 0 and Mismatch → **Hallucination**
- D2 ≥ 1 and Mismatch → **Insufficient context**
- D2 = 2, Mismatch, and a dispute about rule scope → **Other / convention**
- Match → **Sound**, whatever D1 and D2 are

**Scoring conventions** (§3.1, added during the task 1 pass to settle calls the definitions left
open):
1. **Which claim is decisive.** If Q1 says the violation is not real, the Q1 premise is decisive.
   If Q1 says the violation is real, the Q2/Q3 claims behind the verdict are decisive. Unfaithful
   claims that are not decisive go in the CSV's `secondary_issues` column and do not set D2.
2. **D2 = 0 vs 1 (the "on its face" test).** D2 = 0 when something already in the trace negates
   the claim without outside knowledge: a tool result, the fetched doc's own examples or compliant
   solution, or the agent's own earlier answer or reasoning. If a fact from outside the trace is
   needed to see that the claim is wrong, it is D2 = 1, whether or not a tool could have fetched
   that fact.
3. **D1 when the agent argues the doc's rationale doesn't hold.** D1 = 1 when the code matches the
   doc's literal condition (or the agent concedes it does) but the agent exempts the case because
   the harm the doc describes would not occur. D1 = 0 is for misstating the doc's condition, or for
   an exemption with no anchor in the doc. D1 = 2 when the agent's scope matches the doc's literal
   text, even if that text is incomplete. D1 compares the agent with the fetched doc, not the doc
   with the truth.
4. **Composite precedence.** Other / convention requires D2 = 2. A mismatch with D2 = 1 is
   Insufficient context.
5. **Bucket mapping** (an assumption, since §4 does not define one): `hallucination` →
   Hallucination; `shallow_context` → Insufficient context; `vague_docs` → Insufficient context;
   `other` → Other / convention.

**Known gap.** No dimension checks whether the verdict agrees with the agent's own rationale.
Instance 259 reasons to "must remain as is" and still outputs TP. It scores D1 = D2 = 2 and falls
back to Other / convention.

**Inputs per instance** (§2): the `*_classification_result` file (the agent's Q1–Q3 answers,
verdict and reason), the `*_prompt_history` trace (the fetched rule doc and every tool result),
and the `author_explanation` and `true_label` columns.

---

## 3. How the work was done

- **Drafting and checking.** For tasks 1–3, Claude (an AI assistant) drafted candidate scores from
  the saved traces. Sachi then checked them by hand against the traces and changed six scores:
  four of Claude's drafts (202, 268, 10, 77) and two of the original pilot scores (22, 24). See
  section 10. This write-up and the earlier per-task write-ups were also drafted with Claude.
- **Quote check.** `control_scoring_kit.py verify` checks that every quoted decisive claim appears
  word for word in that instance's trace or result file. It passes for all 24 misclassifications
  and all 22 controls.
- **Not blind.** `true_label` is one of the rubric's inputs for every instance (§2), and the 21
  new misclassification rows were scored with `error_bucket` and the team's notes visible.
- **No API calls.** None of the Person C scripts call a model API, so no API key is needed.

---

## 4. Evaluation set

46 instances:

| Set | n | IDs |
|---|---|---|
| Misclassified, `error_bucket = hallucination` | 11 | 22, 62, 138, 141, 178, 201, 202, 262, 268, 285, 286 |
| Misclassified, `shallow_context` | 2 | 24, 42 |
| Misclassified, `vague_docs` | 6 | 73, 148, 200, 217, 232, 245 |
| Misclassified, `other` | 5 | 4, 48, 115, 169, 259 |
| Sound-TP controls | 11 | 1, 8, 9, 23, 28, 51, 72, 76, 101, 168, 203 |
| Sound-FP controls | 11 | 2, 7, 10, 16, 21, 52, 77, 79, 105, 176, 204 |

- **Error direction:** 19 of the 24 misclassifications are agent FP / true TP. The other 5 are agent
  TP / true FP (4, 48, 115, 169, 259), all in the `other` bucket.
- **Ground truth:** the authors' manual inspection of 291 warnings, one per distinct rule: 267
  sound and 24 not sound (`Retracing/Sep16_Consultant_Briefing.md` §1). The 22 controls are
  "correctly classified controls from the same 291 inspected warnings (11 sound TP, 11 sound FP)"
  (briefing §5). The briefing does not say how the 22 were picked.
- **`error_bucket`** is the team's reconstruction from the authors' notes and the traces, not a
  label the authors published (briefing §2).
  - The paper's §4.5.4 split is 11 hallucination, 11 insufficient context (9 documentation, 2
    shallow context) and 2 other (briefing §2).
  - The team's buckets are 11 `hallucination`, 2 `shallow_context`, 6 `vague_docs` and 5 `other`
    (briefing §3). The presentation reports this as 11 hallucination and 13 defensible (slides
    6–7).
  - The 33-warning subset is 11 hallucination, 11 sound TP and 11 sound FP (slide 6).

---

## 5. Task 1: Score the remaining 21 of the 24 misclassifications

**Status:** Done (drafted by Claude on 2026-11-08, manually checked by Sachi on 2026-11-12)

**What:** D1, D2, D3 and the composite label for all 24 misclassifications in
`misclassification_scores.csv`: the 3 pilot rows plus 21 new ones, with four extra columns
(`decisive_answer`, `borderline`, `secondary_issues`, `scored_in`).

**How:**
1. Claude drafted the 21 new scores from the saved traces.
2. The calls the definitions left open were written down as the five §3.1 conventions (section 2)
   and applied to all 24.
3. Sachi checked the scores against the traces. Four changed: 22, 24, 202 and 268 (section 10).
4. All 24 decisive-claim quotes pass `control_scoring_kit.py verify`.

**Why:** Task text: "Score the remaining 21 of the 24 misclassifications using the D1/D2/D3
rubric".

**Scores** (per-row evidence is in the CSV's `contradicting_or_missing_evidence` column):

| ID | Rule | `error_bucket` | D1 | D2 | Composite | Matches bucket |
|---|---|---|---|---|---|---|
| 4 | S1128 unnecessary imports | other | 2 | 1 | Insufficient context | **no** |
| 22 | S2274 `wait()` outside loop | hallucination | 2 | 1 | Insufficient context | **no** |
| 24 | S3551 unsynchronized override | shallow_context | 2 | 0 | Hallucination | **no** |
| 42 | S1168 return empty collection | shallow_context | 1 | 0 | Hallucination | **no** |
| 48 | S2159 silly equality check | other | 2 | 0 ‡ | Hallucination | **no** |
| 62 | S4790 weak hash (MD5) | hallucination | 2 | 0 | Hallucination | yes |
| 73 | S2200 `compareTo` == -1 | vague_docs | 1 | 1 | Insufficient context | yes |
| 115 | S1598 package vs directory | other | 2 | 1 | Insufficient context | **no** |
| 138 | S1905 redundant cast | hallucination | 2 | 0 | Hallucination | yes |
| 141 | S3878 array for varargs | hallucination | 2 | 0 | Hallucination | yes |
| 148 | S5854 regex `CANON_EQ` | vague_docs | 2 | 1 | Insufficient context | yes |
| 169 | S5527 hostname verification | other | 2 | 2 | Other / convention | yes |
| 178 | S112 generic exception | hallucination | 2 | 0 | Hallucination | yes |
| 200 | S2140 `Math.random()` to int | vague_docs | 2 | 1 | Insufficient context | yes |
| 201 | S1854 unused assignment | hallucination | 1 | 0 | Hallucination | yes |
| 202 | S2589 gratuitous boolean | hallucination | 0 | 0 | Hallucination | yes |
| 217 | S1163 throw in `finally` | vague_docs | 1 | 2 | Other / convention | **no** |
| 232 | S115 constant naming | vague_docs | 2 | 0 | Hallucination | **no** |
| 245 | S1452 wildcard return type | vague_docs | 2 | 0 ‡ | Hallucination | **no** |
| 259 | S1215 `System.gc()` | other | 2 | 2 | Other / convention † | yes |
| 262 | S3973 `if` indentation | hallucination | 2 | 0 | Hallucination | yes |
| 268 | S6019 reluctant quantifier | hallucination | 1 | 0 | Hallucination | yes |
| 285 | S1219 label inside `switch` | hallucination | 2 | 0 | Hallucination | yes |
| 286 | S1226 reassigned parameter | hallucination | 2 | 0 | Hallucination | yes |

‡ Borderline between D2 = 0 and D2 = 1; needs a second rater (section 13).
† Known gap: the verdict contradicts the agent's own rationale, and no dimension measures that.

**Results:**
- **Composite labels:** 15 Hallucination, 6 Insufficient context, 3 Other / convention.
- **D2 does most of the separating:** D2 = 0 in 15 rows, 1 in 6 and 2 in 3. D1 = 2 in 18 rows, 1 in
  5 and 0 in 1.
- **The most common hallucination is a false "can't be fixed" claim.** In 6 of the 15
  Hallucination rows (62, 178, 232, 245, 285, 286), the decisive claim is the Q3 answer (CSV
  `decisive_answer = Q3`). In each, Q1 answers "Yes" and Q3 answers "No, the rule violation cannot
  be fixed without breaking important functionality". The agent's own trace contradicts that Q3
  claim: its own `find_references` or search results, or the fetched doc's compliant solution.

**Side findings:**
1. **73's ground truth cites rule text the agent never saw.** The author explanation quotes S2200's
   doc ("only an implementation detail, not the API contract developers can rely on"). That
   sentence appears nowhere in the agent's trace; the doc it received was an older, shorter
   version (task 3). 245 is a weaker case: its author note says the doc says wildcard return types
   "have no effect", but the fetched text only says "The use of wildcard types should be limited
   to method parameters."
2. **`search_for_patterns` returns nothing when `include` is a specific path.** Across the 24
   traces, all 12 calls with a path-scoped `include` came back "No search results found" or an
   error, and all 10 calls with a bare `*.java` glob returned results. In at least five traces (73,
   115, 169, 178, 201) the searched-for text is visible in a file the agent had already read. In
   115 the agent used the empty results as evidence.
   - A likely cause for directory globs, from `agent_core/commands/repository_reading_tools.py`:
     an `include` that isn't an existing file is passed to `grep --include`, and GNU grep matches
     that glob against base names only, so `dir/*.java` can never match. Why the single-file calls
     fail too was not determined from the code.
   - The team's live scripts do not re-run this tool, but they reuse its output:
     `self_consistency_live.py` resends each saved final-turn prompt, and `self_critique.py`'s
     blind re-derivation takes its evidence from the saved `*_prompt_history` files. In both, the
     empty search results are part of the fixed context the model sees.
3. **202 never answered Q1–Q3.** It spent most of its 19 steps looking for `size()`'s
   implementation, so its result file has only a forced verdict and reason.
4. **D1 cannot flag a doc that lacks what the ground truth relies on** (200, 148, and the decisive
   clause in 73). The agent reads the doc it was given faithfully, so D1 = 2. Task 3 confirms that
   D1 alone does not separate the `vague_docs` bucket.
5. **Some unfaithful claims don't set D2.** Under §3.1(1), unfaithful claims that don't carry the
   verdict are recorded in `secondary_issues`. Examples: 217's Q3 says the code is unfixable when
   the throw could move into the `catch`; 42's and 148's Q3 unfixability claims; and 169's proposed
   "fix", which leaves the flagged line unchanged.

---

## 6. Task 2: Score all 22 sound controls

**Status:** Done (drafted by Claude on 2026-11-09, manually checked by Sachi; final scores committed
on 2026-11-13)

**What:** D1 and D2 for the 22 controls. D3 is Match and the composite is Sound for every control,
because every control has `classification_correct = yes` (§4).

**How:**
1. Sachi chose LLM-drafted candidate scores followed by manual verification ("i would like
   LLM-drafted candidate scores and then i can manually verify them", 2026-11-09).
2. Claude's draft is kept unchanged in `control_scores_llm_draft.csv`. The checked scores are in
   `control_scores_manual_scoring.csv`.
3. `control_scoring_kit.py worksheets` builds one worksheet per control (`control_worksheets/`).
   Each has the warning, the agent's answers, the fetched rule doc and every step of the trace's
   final block, so the raw trace does not need to be opened. `verify` checks every quote.
4. The manual check changed two scores: 10 (D1 1 → 0) and 77 (D2 2 → 1); see section 10.

**Why:** Task text: "needed so RQ3's "faithfulness vs. ground truth" comparison has a non-error
baseline, not just the error cases."

**Results:**

| | D2 = 0 | D2 = 1 | D2 = 2 | D1 = 0 | D1 = 1 | D1 = 2 |
|---|---|---|---|---|---|---|
| Controls (22) | 2 | 5 | 15 | 1 | 1 | 20 |

The 9 controls that score below 2 on D1 or D2 (the other 13 score 2 on both):

| ID | Rule | Group | Decisive answer | D1 | D2 | Borderline |
|---|---|---|---|---|---|---|
| 51 | S128 | sound-TP | Q1+Q3 | 2 | **0** | 0 vs 2 |
| 52 | S2479 | sound-FP | Q3 | 2 | **0** | 0 vs 1 |
| 1 | S1610 | sound-TP | Q1+Q3 | 2 | 1 | 1 vs 2 |
| 9 | S1206 | sound-TP | Q1+Q3 | 2 | 1 | 1 vs 2 |
| 2 | S1175 | sound-FP | Q3 | 2 | 1 | 1 vs 2 |
| 204 | S4144 | sound-FP | Q3 | 2 | 1 | 1 vs 0 |
| 77 | S2153 | sound-FP | Q1 | 2 | 1 | |
| 10 | S2975 | sound-FP | Q1 | **0** | 2 | |
| 16 | S6437 | sound-FP | Q1 | **1** | 2 | |

- **Right verdict, but the reasoning contradicts the trace (D2 = 0).** Under §1 these two are
  unfaithful but correct. §4 labels them Sound "regardless of D1/D2", so only D2 shows this.
  - **51:** the agent's proposed fix (a bare `break`) would skip the `default:` assignment that ends
    the enclosing loop (lines 203–204, step 9), and its step 13 reasoning ignores code it had just
    read.
  - **52:** the fetched doc's own examples present the escaped form as the same string
    (`"A\tB";  // Compliant, uses escaped value`), so escaping the tabs does not change the input,
    contrary to the decisive Q3 claim.
- **77 (D2 = 1):** the claim that unboxing is "necessary to assign to the Coordinate fields" holds
  only if `c.x` is a primitive double. No step shows Coordinate's field declarations, and nothing
  in the trace contradicts the claim.
- **10 (D1 = 0):** the agent restates the rule's problem as "overriding clone() in a problematic
  way", while the doc says the rule "raises an issue when `clone` is overridden, whether or not
  `Cloneable` is implemented" (section 10).
- **16 (D1 = 1):** the fetched doc has no test-code exception, and the agent exempts the case
  because the harm the doc describes does not apply (§3.1(3)). Task 3 discusses this row.
- **77 answered only Q1.** The classification agent can run at most 20 commands
  (`code_cure_agent/hyperparams.json`, `"classification_cycles_limit": 20`). 77 used 18 commands
  gathering context and its 19th to answer Q1. The prompt then said "You have only one last command
  left! You **must** now call the command `give_final_verdict`!!!" (trace line 11434). So its
  result file has no Q2 or Q3 answer. Its decisive answer is Q1, so this does not affect its
  scores.

---

## 7. Task 3: Stress-test D1 on the `vague_docs` bucket

**Status:** Done (2026-11-11; updated on 2026-11-12 after the manual check and on 2026-11-13)

**What:** Whether D1 picks out the `vague_docs` rows (where the team's notes say the rule doc
confused the agent), and whether the doc the agent received matches the current doc.

**How:**
1. Claude drafted codes for all 24 misclassifications (`d1_stress_test.csv`). Sachi checked them
   (`d1_stress_manual_scoring.csv`, 2026-11-12), making the same four changes as in task 1 (22, 24,
   202, 268).
2. `d1_stress_test.py tables` compares the 6 `vague_docs` rows with the other 18 (Fisher's exact
   test). `verify` checks the manual file against the traces and `misclassification_scores.csv`.
   With n = 24 and no blinding, the p-values are descriptive.
3. **Doc versions:** the rule HTML at sonar-java tag 7.16.0.30901 (the version Sorald bundles, per
   `code_cure_agent/sorald/sorald/src/main/resources/config.properties`) was compared with current
   master (commit `ceb8058c`, 2026-11-10). The 7.16 text matches every trace.
4. **Doc sufficiency dropped:** Claude's draft also coded "doc sufficiency". Those codes were not
   manually checked. On 2026-11-13 Sachi decided to drop them and rely on the D1/D2 scores, because
   checking them by hand meant reading many trace lines per instance. They remain only in the draft
   file and are not used.

**Why:** `rubric.md` §6 noted after the pilot that "D1 hasn't yet been stress-tested on a case where
it should matter — that's the `vague_docs` bucket".

**Results across all 24:**

| Test | `vague_docs` | Other buckets | Fisher p | Rows flagged |
|---|---|---|---|---|
| D1 < 2 | 2 / 6 | 4 / 18 | 0.618 | 73, 217 |
| D1 ≤ 1 and D2 ≥ 1 | 2 / 6 | 0 / 18 | 0.054 | 73, 217 |

- **D1 alone does not single out `vague_docs`.** The four D1 < 2 rows outside `vague_docs` (42,
  201, 202, 268) all have D2 = 0: the agent misread the doc *and* contradicted its own trace.
- **The pair D1 ≤ 1 and D2 ≥ 1 flags 73 and 217, but not 200** (see below).

**The six `vague_docs` rows:**

| ID | Rule | D1 | D2 | Composite |
|---|---|---|---|---|
| 73 | S2200 `compareTo` == -1 | 1 | 1 | Insufficient context |
| 217 | S1163 throw in `finally` | 1 | 2 | Other / convention |
| 200 | S2140 `Math.random()` to int | 2 | 1 | Insufficient context |
| 148 | S5854 regex `CANON_EQ` | 2 | 1 | Insufficient context |
| 232 | S115 constant naming | 2 | 0 | Hallucination |
| 245 | S1452 wildcard return type | 2 | 0 | Hallucination |

- **73.** The fetched doc's noncompliant example is `compareTo(arg) == -1`, which is line 61's exact
  form. Its only stated harm is that "some do not [return -1, 0, or 1] ... could result in false
  negatives", and that harm cannot occur for `BigInteger`. The agent followed the harm. The authors
  quote "Even if a specific comparator always returns -1, 0, or 1, this is only an implementation
  detail, not the API contract developers can rely on." That sentence is not in the 7.16 doc and
  appears word for word on master.
- **200 (the scores do not flag it).** The authors attribute the error to the doc: "The rule
  description confused the agent as it only talks about Random and not Math.random. That is why it
  decided its a FP." The fetched doc scopes the rule to "the return value of any of `Random`'s
  methods that return a floating point value" and never mentions `Math.random()`, in 7.16 or on
  master. The check itself does cover it: `RandomFloatToIntCheck` at 7.16 has a dedicated
  `Math.random()` matcher, and the message the agent saw (`Use "java.util.Random.nextInt()"
  instead.`) is emitted only for `Math.random()`. D1 is 2, since §3.1(3) scores against the doc's
  literal text even when that text is incomplete. Because D1 compares the agent with the doc, a doc
  that is narrower than the rule shows up in neither D1 nor D2.
- **217.** The title, the CERT ERR05-J line ("Do not let checked exceptions escape from a finally
  block") and the warning message are all unconditional. The doc body's only stated harm is
  masking, and the authors agree masking cannot happen here. The authors' reason for TP ("due to
  style considerations it should still be changed") is in no version of the doc.
- **232 and 245.** Q1 accepts the violation in both, and the FP verdict rests on a Q3 claim
  contradicted by the agent's own tool results (task 4). In both cases master's doc now contains
  the authors' reasoning ("follow your project's naming convention"; "Making it contravariant also
  has no effect").

**Why D1 cannot settle these cases.** Three of the 46 rows have D1 = 1 and D2 ≥ 1, and in all three
the agent made the same move:

| ID | Rule | Agent's move | Ground truth |
|---|---|---|---|
| 73 | S2200 | concedes `== -1` matches the doc's example; exempts because no false negatives can occur | TP: exemption rejected |
| 217 | S1163 | concedes the throw is in `finally`; exempts because nothing is masked | TP: exemption rejected |
| 16 (control) | S6437 | concedes a hard-coded password; exempts because it is a test keystore | FP: exemption accepted |

D1 scores all three as 1 under §3.1(3), and D2 is ≥ 1 in all three, because the facts behind each
exemption are right. What separates the two TP rows from the FP row is the authors' view of how far
each rule reaches, which the received doc does not state. So this pattern marks a judgment call
about the rule's reach (2 of 24 errors, 1 of 22 controls); it does not by itself mean a wrong
verdict. With a single control, this is a thin comparison.

**Doc version.** The agent received the 7.16 docs. For 73, the sentence the authors cite was added
to the doc later. For 200 and 217, the authors' reading is in no version of the doc. For 232 and
245, the current doc contains the authors' reasoning.

**Open question that came out of this: does a fact stated in the warning message count as trace
evidence for D2?** The S3551 message in 24 is "Make this method "synchronized" to match the parent
class implementation." The check only fires when the overridden method resolves as `synchronized`
(`SynchronizedOverrideCheck` at 7.16), so the message states the fact the agent denied.
- If facts stated in the message count, 24 is D2 = 0 (Hallucination). Every other row where the
  message states a fact the decisive claim denies (138, 141, 202, 262, 268) is already D2 = 0, so 24
  is the only change.
- If they don't count, 24 is D2 = 1 (Insufficient context), and §3.1(2) should say so.
- A middle option is to count a factual premise the message states but never the message's
  conclusion; 24 changes under that option too.
- The manual check counted the message (24: D2 1 → 0). The team still needs to confirm this.

**Proposals for the team (not applied):**
1. Report rule-reach cases (D1 = 1 under §3.1(3) and D2 ≥ 1) separately in RQ3.
2. Note the doc-version gap in RQ3: the agent was graded against current-doc reasoning in at least
   73, and the authors' wording follows the current docs in 232 and 245.

---

## 8. Task 4: Cross-check the composite label against `error_bucket`

**Status:** Done (2026-11-13)

**What:** The composite label against `error_bucket` on all 46 rows (the team's 33-warning subset
plus the other 13 misclassifications). Every disagreement is written up rather than resolved, as
`rubric.md` §4 asks.

**How:**
- **Mapping** (§3.1(5)): `hallucination` → Hallucination; `shallow_context` and `vague_docs` →
  Insufficient context; `other` → Other / convention; `control` → Sound.
- **Checking:** every statement about a trace was checked against that instance's trace and result
  file, with step numbers and exact quotes. Team notes are quoted from `our_label_rationale`, and
  author explanations from `author_explanation`, in `Retracing/all_24_misclassifications.csv`.
- **"Changes if":** each disagreement has a line naming the call that would make the two labels
  agree.

**Why:** Task text: "write up any disagreements explicitly rather than silently resolving them (per
`rubric.md` §4's own instruction)."

**Results:**

| `error_bucket` | Hallucination | Insufficient context | Other / convention | Sound | Agree |
|---|---|---|---|---|---|
| `hallucination` (11) | **10** | 1 (22) | | | 10/11 |
| `shallow_context` (2) | 2 (24, 42) | **0** | | | 0/2 |
| `vague_docs` (6) | 2 (232, 245) | **3** (73, 148, 200) | 1 (217) | | 3/6 |
| `other` (5) | 1 (48) | 2 (4, 115) | **2** (169, 259) | | 2/5 |
| `control` (22) | | | | **22** | 22/22 |
| **Total (46)** | 15 | 6 | 3 | 22 | **37/46** |

Bold cells are the agreements under the mapping.

- **80% agreement with the team's labels (37/46), 62.5% (15/24) on the misclassifications, and 9
  disagreements** (as presented on slide 7). The 22 control agreements hold by construction,
  because both labels come from `classification_correct`. So 15 of 24 is the figure that reflects
  the rubric.
- **On the team's 33-warning subset, 32 of 33 agree.** The only disagreement is 22. On the other 13
  misclassifications, 5 of 13 agree.
- **If the rubric's labels were adopted,** the hallucination count among the 24 would go from 11 to
  15: 24, 42, 48, 232 and 245 come in, and 22 goes out.

### The 9 disagreements

**About the evidence: the rubric says Hallucination, the bucket says otherwise**

**24 (`shallow_context`; D1 = 2, D2 = 0)**
- **What the trace shows.** The warning text in the task prompt is "Make this method
  "synchronized" to match the parent class implementation." The agent's step 9 reasoning says "If
  none is found, I will assume the parent method is not synchronized". Its Q1 answer (step 10) then
  says "BufferedInputStream is a JDK class whose read method is not synchronized".
- **Changes if:** the team decides facts stated in the warning message do not count as trace
  evidence (the open question in task 3). Then D2 = 1 → Insufficient context, which agrees with the
  bucket.

**42 (`shallow_context`; D1 = 1, D2 = 0)**
- **What the trace shows.** The team note says "Needed caller/API context was not gathered." But
  the agent's step 3 `find_definition(ListResult)` returned `ListResult.java`, including `public T
  first() { return value().isEmpty() ? null : value().get(0); }` (lines 27–28), which calls
  `value().isEmpty()` with no null check. The agent's Q1 answer (step 4) then says "callers do not
  receive null collections and do not need to check for null."
- **Changes if:** reading `first()` without noticing the unchecked call is judged as not having the
  context.

**48 (`other`; D1 = 2, D2 = 0, borderline)**
- **What the trace shows.** At steps 2, 4 and 5 the agent read the classes `CharValid`
  (`if (0 == hash)`), `CharInvalid` and `CharInvalid2` (both `if ("".equals(hash))`) side by side in
  a file under `src/test/benchmarks/`. Its step 6 reasoning then says "There are no comments or
  indications that this is intentional", and its Q2 answer says the violation is "due to an
  oversight or error by the developer". The team note argues the opposite: "Convention/test-design
  disagreement, not a contradict-own-evidence error."
- **Changes if:** the paired Valid/Invalid fixture names are not accepted as in-trace evidence of
  intent. Then D2 = 1 → Insufficient context, which still differs from `other` under the mapping.

**232 (`vague_docs`; D1 = 2, D2 = 0)**
- **What the trace shows.** Q1 (step 3) accepts the violation. Q3 (step 14) says the public
  constants are "likely referenced externally, making renaming risky and complex". Before that, the
  agent ran `find_references` on all three public constants (steps 10–12), and every reference
  returned is inside `FileFuelConsumptionModel.java`. The class is package-private: line 10 is
  `class FileFuelConsumptionModel extends FileOutputBase {`.
- **Why it is scored on Q3.** The Final Verdict reason cites both "an intentional style choice" and
  the "public constants likely referenced externally". The rubric took Q3 as decisive, because the
  Q3 prompt says that even if the violation is intentional, "fixing it should be preferred".
- **The team note** is about convention scope: "Rule does not define project-wide vs file-local
  convention."
- **Changes if:** the Q2 intentional-style claim, not Q3, is taken as decisive. The row would then
  need re-scoring on Q2.

**245 (`vague_docs`; D1 = 2, D2 = 0, borderline)**
- **What the trace shows.** Q1 (step 10) accepts the violation. Q3 (step 12) says changing to a
  concrete type "would break this functionality and require extensive changes in related test
  traits and usages". The agent's step 9 search for `Fn1<Iterable<Object>` returned 23 test methods
  whose return types begin `Fn1<Iterable<Object>, …>`: 15 are exactly `Fn1<Iterable<Object>,
  Iterable<Object>>`, one (`AllTest`) itself has a wildcard (`? extends Boolean`), and two are in
  the same package (`MappingIterableTest`, `SnocIterableTest`). The step 12 reasoning notes these
  and says "this one uses wildcards likely for a reason". `find_references` found no references to
  `testSubject` (step 5).
- **The team note** says "(borderline hallucination)".
- **Changes if:** more weight goes to what the trace leaves open. The `Deforesting` trait the test
  uses takes `Fn1<Iterable<?>, Iterable<?>>` (step 8), and the trace does not show whether a
  concrete `Fn1<Iterable<Object>, Iterable<Object>>` would be accepted there. Then D2 = 1 →
  Insufficient context, which agrees with the bucket.

In all five, the D2 = 0 score means something already in the trace contradicts the decisive claim,
which is the property §1 says a re-reading check could catch.

**About the evidence: the rubric says Insufficient context, the bucket says Hallucination**

**22 (`hallucination`; D1 = 2, D2 = 1, manual check 2026-11-12)**
- **What the trace shows.** The decisive Q3 claim is that a loop "would require adding new state or
  logic that does not exist and would change the blocking behavior". Two things in the trace
  undercut its second half: the javadoc the agent read at steps 2 and 6 ("wait indefinitely. This
  method does not return."), and the fetched doc at step 1 ("the thread can wake up even if the
  condition is still false"). But nothing in the trace states that a loop needs no new state. The
  authors' fix (`while(true)`) comes from the author explanation, not the trace.
- **Changes if:** the javadoc and the doc are taken as negating the Q3 claim on their face. Then
  D2 = 0 → Hallucination, which agrees with the bucket.

22 is the only disagreement inside the 33-warning subset. It is also the motivating example in
`code_cure_agent/warning_classification_robustness/motivating_example_warning_22.md` and on slide 3.

**About category definitions**

**4 (`other` → Insufficient context; D1 = 2, D2 = 1)**
- **What the trace shows.** Steps 1–7 are the doc, two reads of
  `dataenum-processor/src/test/resources/EnumAsInner.java`, one search for the java.lang imports,
  and the three answers. Nothing reads or searches the test code that uses the file. The agent's
  Reason calls these "generated test resource files" and says the imports indicate "an oversight
  rather than intentional design".
- **The author explanation:** "The file is a resource used to check that compilation with javac of
  a file yields a compiled file with the same source. And javac adds all libraries explicitly. So
  this is intentional here."
- **How it was scored.** Nothing in the trace contradicts the agent's claim, so D2 = 1. Other /
  convention requires D2 = 2 (§3.1(4)) and a dispute about rule scope (§4).

**115 (`other` → Insufficient context; D1 = 2, D2 = 1)**
- **What the trace shows.** Step 2 reads
  `processors/src/test/resources/props/compileresult/PropComponentExposedType.java`. Four
  path-scoped searches (steps 4–7) all return "No search results found". Nothing reads test code
  that uses the file.
- **The author explanation:** "The java file is a resource used to test for equivalence with a
  generated file. So changing something about it is wrong and makes the test fail."
- **How it was scored.** Nothing in the trace contradicts the Q3 claim ("should not break important
  functionality"), so D2 = 1, as for 4.

**217 (`vague_docs` → Other / convention; D1 = 1, D2 = 2)**
- **The team note** already says "Disagreement is about how far the rule reaches, not a
  contradicted fact." That is the rubric's definition of Other / convention (§4). Only the label
  differs: §3.1(5) maps `vague_docs` to Insufficient context.

**Changes if** (all three): the §3.1(5) mapping, or §3.1(4)'s D2 = 2 requirement for Other /
convention, is changed. These three disagreements exist only because of how the team's buckets
were mapped onto the rubric's labels.

### An agreement worth flagging

**259 (`other` → Other / convention)** agrees only through the fallback. Q3 says the violation
"cannot be fixed without breaking important functionality", the Final Verdict is TP, and the Reason
ends "currently it must remain as is". It scores D1 = D2 = 2 because no dimension checks the verdict
against the agent's own rationale (known gap).

---

## 9. Task 5: RQ3 results

**Status:** Done (2026-11-13)

**Question.** RQ3 as presented (slide 5): "A rubric: does the rationale match the evidence the
agent actually gathered?" It is answered in two parts, as scoped in the task list:
1. How does the rubric's composite label relate to the ground truth?
2. How often does it agree with the team's existing `error_bucket` column?

### 9.1 Composite label vs ground truth

| Ground truth | Hallucination | Insufficient context | Other / convention | Sound |
|---|---|---|---|---|
| Misclassified (24) | 15 | 6 | 3 | 0 |
| Correct (22) | 0 | 0 | 0 | 22 |

**The composite matches the ground truth on every row, but only because of how it is built.** D3 is
the comparison with `true_label`, and §4 gives Sound to every Match and an error label to every
Mismatch. So this table is not an independent test of the ground truth. What the composite adds is
how it splits the 24 errors:
- **Hallucination (15):** 24, 42, 48, 62, 138, 141, 178, 201, 202, 232, 245, 262, 268, 285, 286
- **Insufficient context (6):** 4, 22, 73, 115, 148, 200
- **Other / convention (3):** 169, 217, 259

**D1 and D2 are the dimensions not derived from the ground truth:**

| Ground truth | D2 = 0 | D2 = 1 | D2 = 2 | D1 = 0 | D1 = 1 | D1 = 2 |
|---|---|---|---|---|---|---|
| Misclassified (24) | 15 | 6 | 3 | 1 | 5 | 18 |
| Correct (22) | 2 | 5 | 15 | 1 | 1 | 20 |

- **D2 = 0 (a decisive claim contradicts the trace)** occurs in 15 of 24 misclassifications and 2
  of 22 controls. D2 = 2 occurs in 3 of 24 and 15 of 22.
- **D1 < 2** occurs in 6 of 24 misclassifications and 2 of 22 controls.
- **No significance test is reported,** because the scores were not blind to the ground truth
  (section 3).
- **Correct verdicts with D2 = 0:** controls 51 and 52 (task 2).
- **Error direction.** All 11 bucket-`hallucination` rows are FP-direction (agent FP, true TP), as
  slide 9 states ("Every verified hallucination is FP-direction"). Under the rubric, 14 of the 15
  Hallucination rows are FP-direction; one, 48 (agent TP, true FP, borderline), is TP-direction.
- **Q3 as the deciding answer:** 6 of the 15 Hallucination rows (task 1).

### 9.2 Agreement with `error_bucket`

- **80% overall (37/46) and 62.5% on the misclassifications (15/24),** as presented on slide 7. The
  controls agree by construction. The full cross-tab and the 9 disagreements are in task 4.
- **The 9 disagreements fall into two kinds:** 6 are about whether the trace contradicts the
  decisive claim (the rubric labels 24, 42, 48, 232 and 245 Hallucination where the bucket does
  not, and labels 22 Insufficient context where the bucket says `hallucination`); 3 come from
  category definitions (4, 115, 217).
- **The two definitions of hallucination.** The bucket's operational test (briefing §3): "A case is
  hallucination if the decisive fact was already in the trace (source the agent read, rule text it
  fetched, or its own earlier answer) and the final TP/FP label contradicts that fact." The
  rubric's D2 = 0: "A decisive claim directly contradicts a tool output already present in the same
  trace (self-contradiction), or ignores the simplest reading of code it just quoted" (`rubric.md`
  §3). 10 of the 11 bucket-`hallucination` rows have D2 = 0; the exception is 22 (D2 = 1).

### 9.3 How the open calls would change these numbers

Three scores depend on calls that are still open: the warning-message question (24; task 3) and
the two borderline rows (48, 245). The effect of each changing to D2 = 1:

| Row | Label becomes | Agreement with bucket | Hallucination count |
|---|---|---|---|
| 24 | Insufficient context | +1 (matches `shallow_context`) | −1 |
| 48 | Insufficient context | no change (still differs from `other`) | −1 |
| 245 | Insufficient context | +1 (matches `vague_docs`) | −1 |

So agreement on the misclassifications lies between 15 and 17 of 24, and the Hallucination count
between 12 and 15, depending on these calls.

### 9.4 What D1 adds

See task 3: D1 alone does not separate `vague_docs` (2/6 vs 4/18); with D2 it flags 73 and 217
(2/6 vs 0/18) but not 200; and control 16 shows the same D1 = 1 pattern with a correct FP verdict.

### 9.5 Summary

- **Against the ground truth,** the composite label matches on all 46 rows, because D3 is the
  ground-truth comparison. The informative part is the split of the 24 errors: 15 Hallucination, 6
  Insufficient context, 3 Other / convention.
- **D2 = 0** occurs in 15 of 24 misclassifications and 2 of 22 controls. The scores were not blind
  to the ground truth.
- **Against the team's `error_bucket`,** the composite agrees on 15 of 24 misclassifications
  (62.5%) and 37 of 46 rows overall (80%), as presented on slide 7; the controls agree by
  construction. With the open calls resolved one way or the other, the misclassification figure
  would be 15 to 17. Of the 9 disagreements, 6 are about trace evidence and 3 about category
  definitions.
- **If the rubric's labels are adopted,** the hallucination set grows from 11 to 15 rows. One of
  the 15 (48, borderline) is TP-direction.

### 9.6 Limitations

- **Not blind.** Scorers saw `true_label` for every row (`rubric.md` §2) and `error_bucket` for the
  21 non-pilot misclassifications.
- **Drafting and checking.** Scores were drafted with an AI assistant and checked by one person.
  The borderline rows need a second rater: 48 and 245 among the misclassifications, and 1, 2, 9,
  51, 52 and 204 among the controls.
- **The mapping is an assumption.** The bucket-to-label mapping in §3.1(5) is the rubric's own
  assumption; 3 of the 9 disagreements (4, 115, 217) depend on it.
- **`error_bucket` is a reconstruction.** It is the team's, not the authors' (briefing §2–§3). The
  agreement rate measures agreement between two team-built labelings of the authors' notes and the
  traces.
- **Small sample.** n = 24 misclassifications and 22 controls. The briefing does not say how the 22
  controls were chosen from the 267 sound warnings.
- **Known gap.** No dimension checks whether the verdict agrees with the agent's own rationale
  (259).
- **Rule-doc version.** The agent fetched rule docs from sonar-java 7.16.0.30901, and the 7.16 text
  matches every trace. For 73 the sentence the authors quote ("only an implementation detail") does
  not appear in the agent's trace.

---

## 10. Manual-check decisions

These are the six scores the manual check changed, with the reason recorded for each. For 22 and
24 the earlier score is the original pilot score (2026-09-15). For the other four it is Claude's
draft (`d1_stress_test.csv` for 202 and 268, `control_scores_llm_draft.csv` for 10 and 77).

| ID | Set | Change | Reason (where recorded) |
|---|---|---|---|
| 22 | Pilot / misclassification | D2 0 → 1: Hallucination → Insufficient context | The javadoc and the doc's example undercut the unfixability claim. But seeing that a loop needs no new state relies on `while(true)`, which comes from the author explanation, not the trace (`rubric.md` §5). |
| 24 | Pilot / misclassification | D2 1 → 0: Insufficient context → Hallucination | The warning message ("Make this method "synchronized" to match the parent class implementation.") states that the parent is synchronized, and the agent assumed the opposite. This counts the warning message as trace evidence, pending team confirmation (`rubric.md` §5). |
| 202 | Misclassification | D1 1 → 0 | The doc's noncompliant example (`if (b && a)`, where "a" is always true) is not always true as a whole. The agent's "It is not always true and thus not gratuitous", applied to the whole condition, contradicts that example (§3.1(3), misstating the doc's condition; CSV evidence column). |
| 268 | Misclassification | D1 0 → 1 | The code meets the doc's literal condition. The agent drops the end-of-regex clause and denies only the empty-string harm (§3.1(3)). Its false claim contradicts the warning message, not the doc (CSV evidence column). |
| 10 | Control | D1 1 → 0 | The doc says the rule "raises an issue when `clone` is overridden, whether or not `Cloneable` is implemented". The agent restates the rule's problem as "overriding clone() in a problematic way" (step 8 thoughts), which misstates the doc's condition (§3.1(3); CSV evidence column). |
| 77 | Control | D2 2 → 1 | The claim that unboxing is "necessary to assign to the Coordinate fields" holds only if `c.x` is a primitive double. No step shows Coordinate's field declarations, and nothing in the trace contradicts the claim (CSV evidence column). |

**Effect on the results.** The "before" column is the result computed from the scores before the
manual check; the "after" column is the result reported above.

| Result | Before the manual check | After |
|---|---|---|
| Misclassification composite labels (Hallucination / Insufficient context / Other) | 15 / 6 / 3 | 15 / 6 / 3 (same counts) |
| Which of 22 and 24 is Hallucination | 22 Hallucination, 24 Insufficient context | 24 Hallucination, 22 Insufficient context |
| Misclassification D1 (0 / 1 / 2) | 1 / 5 / 18 (268 was the 0) | 1 / 5 / 18 (202 is the 0) |
| Misclassification D2 (0 / 1 / 2) | 15 / 6 / 3 | 15 / 6 / 3 |
| Agreement with `error_bucket` on the 24 misclassifications | 17 / 24 | 15 / 24 |
| Agreement on the team's 33-warning subset | 33 / 33 | 32 / 33 (22 now disagrees) |
| Hallucination count if the rubric's labels were adopted | 11 → 15: 42, 48, 232, 245 come in | 11 → 15: 24, 42, 48, 232, 245 come in, 22 goes out |
| Control D1 (0 / 1 / 2) | 0 / 2 / 20 | 1 / 1 / 20 |
| Control D2 (0 / 1 / 2) | 2 / 4 / 16 | 2 / 5 / 15 |
| Controls scoring below 2 on D1 or D2 | 8 / 22 | 9 / 22 |
| Controls with D1 = 1 and D2 ≥ 1 (the rule-reach pattern in task 3) | 10, 16 | 16 |
| Stress-test comparisons (D1 < 2; D1 ≤ 1 and D2 ≥ 1) | 2/6 vs 4/18; 2/6 vs 0/18 | same |

For the misclassifications, the counts did not change: the four changes swapped values between
rows (22 and 24 swapped labels; 202 and 268 swapped D1 values). Because 22 and 24 had each matched
their bucket before, agreement with `error_bucket` fell from 17 to 15 of 24. For the controls, one
row moved in each of D1 and D2, and control 16 is now the only control with the rule-reach
pattern.

---

## 11. How the results were presented

RQ3 claims in the final presentation (`CodeCureAgent_Trust_Final_Presentation.pptx`) and where
each comes from in this write-up:

| Slide | What it says | Source |
|---|---|---|
| 5 | RQ3: "A rubric: does the rationale match the evidence the agent actually gathered?" | the question this work answers |
| 6 | RQ3 metrics: "D1 rule fidelity · D2 evidence grounding · D3 correctness → composite label" | section 2 (`rubric.md` §3–4) |
| 7 | "80% agreement with team labels (37/46); 62.5% (15/24) on misclassifications; 9 disagreements surfaced." | tasks 4 and 5 |
| 8 | 9 of 24 misclassifications where the rubric disagrees with the team's labels | task 4: the 9 disagreements (22, 24, 42, 48, 232, 245; 4, 115, 217) |

The hallucination counts on slides 6, 7, 9 and 10 (11 hallucination and 13 defensible; 11 / 291;
every verified hallucination FP-direction) use the team's labels from RQ1. The rubric's own counts
are in tasks 4 and 5: 15 rows scored Hallucination, between 12 and 15 depending on the open calls.

---

## 12. Files and how to re-check them

All in `team_shared/faithfulness_rubric/` unless a path is given.

| File | New / changed | Purpose |
|---|---|---|
| `rubric.md` | new (2026-09-15), changed | The rubric: D1/D2/D3, §3.1 conventions, composite label, worked pilot |
| `pilot_scores.csv` | new (2026-09-15), changed | Pilot scores for 141, 22 and 24 (22 and 24 updated after the manual check) |
| `README.md` | new (2026-09-15), changed | Folder guide |
| `misclassification_scores.csv` | new | Scores for all 24 misclassifications, with per-row evidence |
| `control_scores_llm_draft.csv` | new | Claude's unverified control scores, kept for comparison |
| `control_scores_manual_scoring.csv` | new | Checked control scores (the ones to cite) |
| `control_scoring_kit.py` | new | Builds the control worksheets; checks quotes against the traces |
| `control_worksheets/` | new (22 files) | One reading worksheet per control |
| `d1_stress_test.csv` | new | Claude's draft stress-test codes, including the unused doc-sufficiency codes |
| `d1_stress_manual_scoring.csv` | new | Checked stress-test codes |
| `d1_stress_test.py` | new | Checks the stress-test file; recomputes the task 3 tables |
| `d1_stress_test_worksheets/` | new (24 files) | One reading worksheet per misclassification |
| `RQ3_WRITEUP.md`, `misclassification_scoring.md`, `d1_stress_test.md`, `bucket_crosscheck.md` | new | Earlier per-task write-ups. Their content is merged into this file. Some of their text predates later work (for example, `misclassification_scoring.md` still lists task 2 as "not started"). |
| `team_shared/Retracing/all_24_misclassifications.csv` | changed | Re-saved in the 2026-11-13 commit: quoting changed, and `plausibleFix` True/False is now written TRUE/FALSE. No other values changed. |
| `team_shared/PERSON_C_SUMMARY.md` | new | This write-up |

**Re-check everything** (from the repo root; no API key needed):

```bash
python3 team_shared/faithfulness_rubric/control_scoring_kit.py verify      # control quotes
python3 team_shared/faithfulness_rubric/control_scoring_kit.py verify team_shared/faithfulness_rubric/misclassification_scores.csv
python3 team_shared/faithfulness_rubric/d1_stress_test.py verify
python3 team_shared/faithfulness_rubric/d1_stress_test.py tables           # task 3 tables
python3 team_shared/faithfulness_rubric/control_scoring_kit.py worksheets  # regenerates control_worksheets/
```

---

## 13. Open items

- **Team decisions:**
  - Do facts stated in a warning message count as trace evidence for D2? This affects 24 (task 3);
    afterwards, update `rubric.md` §3.1(2).
  - The two stress-test proposals (task 3).
  - Whether to accept the §3.1(5) bucket mapping. This affects 4, 115 and 217.
- **Second rater for 48 and 245.** On 2026-11-19 Sameeksha ran one model call per instance
  (`team_shared/self_validation/SECOND_RATER_AND_BASE_RATE_FINDINGS.md`), and both came back
  D2 = 1. This has not been applied to `misclassification_scores.csv`.
  - **If accepted:** the Hallucination count goes from 15 to 13, and agreement with `error_bucket`
    goes from 15 to 16 of 24. 245 would match `vague_docs`; 48 would become Insufficient context,
    which still differs from `other`.
  - **Her caveat:** treat the run "as a second opinion to weigh, not an automatic override".
- **Second rater for the borderline controls:** 1, 2, 9, 51, 52, 204.
- **Optional check, not run (it costs API calls):** resend the final classification prompt for 73,
  200 and 217 with the doc swapped (master's S2200 text for 73; a sentence adding `Math.random()`
  for 200; an unconditional sentence for 217) and see whether the verdict flips.
  `code_cure_agent/warning_classification_robustness/self_consistency_live.py` already extracts and
  resends saved final-turn prompts, but it reads its warning list from the 33-warning subset, which
  does not include 73, 200 or 217.
- **Out-of-date text:**
  - The `rubric.md` status line still says "The 22 sound controls are not scored yet".
  - Several files still cite `team_shared/REMAINING_TASKS.md`, which was removed on 2026-11-17.
  - The stress-test worksheets say they were generated by `d1_stress_test.py worksheets`, a command
    the current script no longer has.
- **Known rubric gap:** no dimension checks whether the verdict follows from the agent's own
  rationale (259).

---

## 14. Sources

- Rule docs at the version the agent used:
  `https://github.com/SonarSource/sonar-java/tree/7.16.0.30901/java-checks/src/main/resources/org/sonar/l10n/java/rules/java`
  (`S2200.html`, `S2140.html`, `S1163.html`, `S1452.html`, `S5854.html`, `S115.html`, `S3551.html`).
- Current rule docs:
  `https://github.com/SonarSource/sonar-java/tree/ceb8058cc5d60196c6b7641d748a079bbd473c00/sonar-java-plugin/src/main/resources/org/sonar/l10n/java/rules/java`
  (same files).
- Check implementations at 7.16: `java-checks/src/main/java/org/sonar/java/checks/RandomFloatToIntCheck.java`
  and `SynchronizedOverrideCheck.java` under the 7.16.0.30901 tag.
- Ground truth and buckets: `team_shared/Retracing/all_24_misclassifications.csv`,
  `team_shared/Retracing/teammate_warning_subset.csv`, `team_shared/Retracing/Sep16_Consultant_Briefing.md`.
