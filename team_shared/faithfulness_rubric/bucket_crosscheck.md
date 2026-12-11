# Composite Label vs `error_bucket`: Cross-Check on All 46 Rows

**As of:** 2026-11-13. This covers the fourth Person C task in `team_shared/REMAINING_TASKS.md`
(cross-check the rubric's composite label against the team's `error_bucket` column for the full
33+ set, and write up disagreements rather than resolving them, per `rubric.md` §4).

**Rows.** The team's 33-warning subset (`Retracing/teammate_warning_subset.csv`: 11
`hallucination`, 22 `control`) plus the other 13 of the 24 misclassifications
(`Retracing/all_24_misclassifications.csv`): 46 distinct instances. The 11 `hallucination` rows
have the same `error_bucket` in both files.

**Scores.** `misclassification_scores.csv` for the 24 misclassifications (including the
2026-11-12 manual check) and `control_scores_manual_scoring.csv` for the 22 controls.

**Mapping.** §4 does not define one, so this uses §3.1(5): `hallucination` → Hallucination;
`shallow_context` and `vague_docs` → Insufficient context; `other` → Other / convention. For the
controls, `control` → Sound: the Retracing README describes them as "22 Sound controls", and
every one has `classification_correct = yes`.

**How the claims were checked.** Every statement about a trace below was checked against that
instance's `*_prompt_history` and `*_classification_result` files, and step numbers refer to the
trace's final block. Team notes are quoted from `our_label_rationale` and author explanations
from `author_explanation` in `all_24_misclassifications.csv`.

**Caveats.**
- The 21 non-pilot misclassifications were scored with `error_bucket` and the team notes visible
  (`misclassification_scoring.md`), so agreement on those rows is not independent.
- 48 and 245 are borderline and need a second rater.
- 24's label depends on an open team question (whether facts in the warning message count as
  trace evidence; `d1_stress_test.md`).

---

## Headline

- **37 of 46 agree (80%).**
  - On the team's 33-warning subset: 32/33. The only disagreement is 22.
  - On the other 13 misclassifications: 5/13.
- **The 22/22 agreement on the controls holds by construction.** `error_bucket = control` comes
  from `classification_correct = yes`, and the composite is Sound whenever D3 = Match
  (`rubric.md` §4), so both labels come from the same correctness label. They agree whatever D1
  and D2 say, and the controls test nothing about faithfulness here. The informative figure is
  **15 of 24 on the misclassifications**: `hallucination` 10/11, `shallow_context` 0/2,
  `vague_docs` 3/6, `other` 2/5.
- **All 9 disagreements are misclassifications, of two kinds.**
  - Six are about the evidence: does something already in the trace contradict the agent's
    decisive claim? These are 22, 24, 42, 48, 232 and 245.
  - Three are about category definitions: 4, 115 and 217.
- **Effect on the hallucination count.**
  - **Across the 24 misclassifications:** if the team accepts the rubric's labels, the count goes
    from 11 to 15. 24, 42, 48, 232 and 245 come in; 22 goes out.
  - **Within the 33-warning subset:** only 22 changes. The Retracing README describes that
    subset's `hallucination` rows as "cases self-consistency / self-validation should try to
    catch", and 22 is one of them.
- **9 of 22 controls score below 2 on D1 or D2.** §4 labels every correct verdict Sound
  "regardless of D1/D2", so the label cross-check cannot show these. See the controls section.

## Bucket vs composite

| `error_bucket` | Hallucination | Insufficient context | Other / convention | Sound | Agree |
|---|---|---|---|---|---|
| `hallucination` (11) | **10** | 1 (22) | | | 10/11 |
| `shallow_context` (2) | 2 (24, 42) | **0** | | | 0/2 |
| `vague_docs` (6) | 2 (232, 245) | **3** (73, 148, 200) | 1 (217) | | 3/6 |
| `other` (5) | 1 (48) | 2 (4, 115) | **2** (169, 259) | | 2/5 |
| `control` (22) | | | | **22** | 22/22 |
| **Total (46)** | 15 | 6 | 3 | 22 | **37/46** |

Bold cells are the agreements under the mapping above.

## The 9 disagreements

Each row gives what the trace shows and the call that would change the rubric's label. The full
evidence is in `misclassification_scores.csv`.

### About the evidence: the rubric says Hallucination, the bucket says otherwise

**24 (`shallow_context`; D1 = 2, D2 = 0)**
- **What the trace shows.** The warning text in the task prompt is "Make this method
  "synchronized" to match the parent class implementation." The agent's step 9 reasoning says
  "If none is found, I will assume the parent method is not synchronized". Its Q1 answer (step 10)
  then says "BufferedInputStream is a JDK class whose read method is not synchronized".
- **Changes if:** the team decides facts stated in the warning message do not count as trace
  evidence (the open question in `d1_stress_test.md`). Then D2 = 1 → Insufficient context, which
  agrees with the bucket.

**42 (`shallow_context`; D1 = 1, D2 = 0)**
- **What the trace shows.** The team note says "Needed caller/API context was not gathered."
  But the agent's step 3 `find_definition(ListResult)` returned `ListResult.java`, including
  `public T first() { return value().isEmpty() ? null : value().get(0); }` (lines 27–28), which
  calls `value().isEmpty()` with no null check. The agent's Q1 answer (step 4) then says
  "callers do not receive null collections and do not need to check for null."
- **Changes if:** reading `first()` without noticing the unchecked call is judged as not having
  the context.

**48 (`other`; D1 = 2, D2 = 0, borderline)**
- **What the trace shows.** At steps 2, 4 and 5 the agent read the classes `CharValid`
  (`if (0 == hash)`), `CharInvalid` and `CharInvalid2` (both `if ("".equals(hash))`) side by side
  in a file under `src/test/benchmarks/`. Its step 6 reasoning then says "There are no comments
  or indications that this is intentional", and its Q2 answer says the violation is "due to an
  oversight or error by the developer". The team note argues the opposite: "Convention/test-design
  disagreement, not a contradict-own-evidence error."
- **Changes if:** the paired Valid/Invalid fixture names are not accepted as in-trace evidence of
  intent. Then D2 = 1 → Insufficient context, which still differs from `other` under the mapping.

**232 (`vague_docs`; D1 = 2, D2 = 0)**
- **What the trace shows.**
  - Q1 (step 3) accepts the violation.
  - Q3 (step 14) says the public constants are "likely referenced externally, making renaming
    risky and complex".
  - Before that, the agent ran `find_references` on all three public constants (steps 10–12).
    Every reference returned is inside `FileFuelConsumptionModel.java`.
  - The class is package-private: line 10 is `class FileFuelConsumptionModel extends
    FileOutputBase {`.
- **Why it is scored on Q3.** The Final Verdict reason cites both "an intentional style choice"
  and the "public constants likely referenced externally". The rubric took Q3 as decisive
  (`decisive_answer` in the CSV), because the Q3 prompt says that even if the violation is
  intentional, "fixing it should be preferred".
- **The team note** is about convention scope: "Rule does not define project-wide vs file-local
  convention."
- **Changes if:** the Q2 intentional-style claim, not Q3, is taken as decisive. The row would
  then need re-scoring on Q2.

**245 (`vague_docs`; D1 = 2, D2 = 0, borderline)**
- **What the trace shows.**
  - Q1 (step 10) accepts the violation.
  - Q3 (step 12) says changing to a concrete type "would break this functionality and require
    extensive changes in related test traits and usages".
  - The agent's step 9 search for `Fn1<Iterable<Object>` returned 23 test methods whose return
    types begin `Fn1<Iterable<Object>, …>`:
    - 15 are exactly `Fn1<Iterable<Object>, Iterable<Object>>`;
    - one (`AllTest`) itself has a wildcard (`? extends Boolean`);
    - two are in the same package (`MappingIterableTest`, `SnocIterableTest`).
  - The step 12 reasoning notes these and says "this one uses wildcards likely for a reason".
  - `find_references` found no references to `testSubject` (step 5).
- **The team note** says "(borderline hallucination)".
- **Changes if:** more weight goes to what the trace leaves open. The `Deforesting` trait the
  test uses takes `Fn1<Iterable<?>, Iterable<?>>` (step 8), and the trace does not show whether a
  concrete `Fn1<Iterable<Object>, Iterable<Object>>` would be accepted there. Then D2 = 1 →
  Insufficient context, which agrees with the bucket.

In all five, the D2 = 0 score means something already in the trace contradicts the decisive
claim. That is the property §1 says a re-reading check could catch.

### About the evidence: the rubric says Insufficient context, the bucket says Hallucination

**22 (`hallucination`; D1 = 2, D2 = 1, manual check 2026-11-12)**
- **What the trace shows.** The decisive Q3 claim is that a loop "would require adding new state
  or logic that does not exist and would change the blocking behavior". Two things in the trace
  undercut its second half:
  - the javadoc the agent read at steps 2 and 6: "wait indefinitely. This method does not
    return.";
  - the fetched doc at step 1: "the thread can wake up even if the condition is still false".
  But nothing in the trace states that a loop needs no new state. The authors' fix (`while(true)`)
  comes from the author explanation, not the trace.
- **Changes if:** the javadoc and the doc are taken as negating the Q3 claim on their face. Then
  D2 = 0 → Hallucination, which agrees with the bucket.

22 is the only disagreement inside the 33-warning subset. It is also the motivating example in
`code_cure_agent/warning_classification_robustness/motivating_example_warning_22.md`.

### About category definitions

**4 (`other` → Insufficient context; D1 = 2, D2 = 1)**
- **What the trace shows.**
  - Steps 1–7: the doc, two reads of `dataenum-processor/src/test/resources/EnumAsInner.java`,
    one search for the java.lang imports, and the three answers.
  - Nothing reads or searches the test code that uses the file.
  - The agent's Reason calls these "generated test resource files" and says the imports indicate
    "an oversight rather than intentional design".
- **The author explanation:** "The file is a resource used to check that compilation with javac
  of a file yields a compiled file with the same source. And javac adds all libraries
  explicitly. So this is intentional here."
- **How it was scored.** Nothing in the trace contradicts the agent's claim, so D2 = 1. Other /
  convention requires D2 = 2 (§3.1(4)) and a dispute about rule scope (§4).

**115 (`other` → Insufficient context; D1 = 2, D2 = 1)**
- **What the trace shows.**
  - Step 2 reads `processors/src/test/resources/props/compileresult/PropComponentExposedType.java`.
  - Four path-scoped searches (steps 4–7) all return "No search results found".
  - Nothing reads test code that uses the file.
- **The author explanation:** "The java file is a resource used to test for equivalence with a
  generated file. So changing something about it is wrong and makes the test fail."
- **How it was scored.** Nothing in the trace contradicts the Q3 claim ("should not break
  important functionality"), so D2 = 1, as for 4.

**217 (`vague_docs` → Other / convention; D1 = 1, D2 = 2)**
- **The team note** already says "Disagreement is about how far the rule reaches, not a
  contradicted fact." That is the rubric's definition of Other / convention (§4).
- Only the label differs: §3.1(5) maps `vague_docs` to Insufficient context.

**Changes if** (all three): the §3.1(5) mapping, or §3.1(4)'s D2 = 2 requirement for Other /
convention, is changed. These three disagreements exist only because of how the team's buckets
were mapped onto the rubric's labels.

## An agreement worth flagging

**259 (`other` → Other / convention)** agrees only through the fallback.
- Q3 says the violation "cannot be fixed without breaking important functionality".
- The Final Verdict is TP, and the Reason ends "currently it must remain as is".
- It scores D1 = D2 = 2 because no dimension checks the verdict against the agent's own
  rationale (`rubric.md` §3.1, known gap).

## The controls: the labels agree, but not every control scores 2

The 22 controls agree on the label by construction (see the headline). D1 and D2 still vary.
Scores are from `control_scores_manual_scoring.csv`. The borderline notes are that file's
`borderline` column.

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

The other 13 controls score D1 = D2 = 2.

- **D2 = 0 occurs in 2 of 22 controls, as well as in 15 of 24 misclassifications.** Under §1
  ("Unfaithful — the rationale contradicts something already present in the agent's own trace")
  these two are unfaithful but correct. The composite and the bucket both call them sound;
  only D2 shows the problem. For 51 and 52 the CSV's evidence column states what in the trace
  contradicts the claim.
- **77 is D2 = 1.** The decisive claim that the unboxing is "necessary to assign to the
  Coordinate fields" holds only if `c.x` is a primitive double, and no step shows Coordinate's
  field declarations. Nothing in the trace contradicts the claim (CSV evidence column).
- **10 and 16 are the controls with D1 < 2.**
  - **16:** its evidence column scores D1 = 1 under §3.1(3): the fetched doc has no test-code
    exception, and the agent exempts the case because the harm the doc describes does not
    apply. The true label is FP; the author explanation says "Hardcoded password in a test file.
    This is intentional for testing and not security sensitive." The misclassifications with
    D1 = 1 and D2 ≥ 1 are 73 and 217 (`d1_stress_test.md`).
  - **10:** D1 = 0 in the manual check (the draft scored D1 = 1 under §3.1(3)). The fetched doc
    says the rule "raises an issue when `clone` is overridden, whether or not `Cloneable` is
    implemented", and its compliant solution has no clone(). The agent restates the rule's
    problem as "overriding clone() in a problematic way" (step 8 thoughts), which §3.1(3) scores
    0 ("misstating the doc's condition"). In 16 the agent concedes the doc's condition and then
    exempts the case; in 10 the reasoning behind Q1 states a narrower rule.

## For the RQ3 write-up (task 5)

- Report agreement as **15/24 on the misclassifications**. 37/46 overall is correct, but the
  controls contribute 22 agreements by construction.
- Report the 9 disagreements by kind: 6 about the evidence, 3 about category definitions.
- Report the 2 D2 = 0 controls separately as right-verdict, unfaithful-reasoning cases. The
  label cross-check cannot surface them.
- Open calls that would change these numbers:
  - the warning-message question (24)
  - a second rater for 48 and 245
  - whether the team accepts the §3.1(5) mapping (4, 115, 217)
