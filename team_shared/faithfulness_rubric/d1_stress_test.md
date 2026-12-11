# D1 Stress Test: the `vague_docs` Bucket

**As of:** 2026-11-11, updated 2026-11-12 after the manual check and 2026-11-13 (doc-sufficiency
check dropped). This covers the third Person C task in `team_shared/REMAINING_TASKS.md`
(stress-test D1 on the `vague_docs` bucket).
**Data:** `d1_stress_manual_scoring.csv` (one row per misclassification, 24 rows). Claude's draft
codes are in `d1_stress_test.csv`. Run
`python3 team_shared/faithfulness_rubric/d1_stress_test.py verify` to check the manual file against
the traces and `misclassification_scores.csv`, and `... tables` to recompute the comparisons below.
**Provenance and caveats.** Drafted with an AI assistant (Claude) from the saved traces and the
sonar-java source, like the 21-instance pass. The manual check (2026-11-12) changed D1/D2 for 22,
24, 202 and 268 (see `misclassification_scoring.md`). Control scores come from the manually
checked `control_scores_manual_scoring.csv`. The D1/D2 scores were assigned with the
`error_bucket` column visible. With n = 24 and no blinding, read the p-values as descriptive.
Claude's draft also coded doc sufficiency (`gt_basis`, `doc_sufficiency` and two clause columns,
still in `d1_stress_test.csv`). Those codes were not manually checked, so they were removed from
the manual file and are not used here; the results below rest on the D1/D2 scores only.

---

## Headline

- **D1 on its own does not single out `vague_docs`.** D1 < 2 in 2/6 `vague_docs` rows vs 4/18
  others (Fisher p = 0.62). This confirms finding 4 of `misclassification_scoring.md`.
- **D1 < 2 means different things in different buckets, and D2 tells them apart.** All four
  D1 < 2 rows outside `vague_docs` (42, 201, 202, 268) also have D2 = 0: the agent misread the
  doc *and* contradicted its own trace. The `vague_docs` rows with D1 < 2 have D2 ≥ 1. The pair
  **D1 ≤ 1 and D2 ≥ 1** flags 73 and 217, which is 2/6 `vague_docs` rows vs 0/18 others
  (p = 0.054). It does not flag 200, where the agent read the doc faithfully (D1 = 2) and the
  authors put the error down to the doc itself (limitation, below).
- **The same move is scored "right" when the authors agree with it.** In sound control 16 the
  agent makes the move it makes in 73 and 217, and gets the same scores (D1 = 1, D2 ≥ 1). It
  concedes the doc's literal condition, then exempts the case because the harm the doc describes
  does not occur. There the authors agreed (FP). So D1 = 1 here marks a judgment call about how
  far the rule reaches, which the doc does not settle. It is not a faithfulness failure.
- **The other four `vague_docs` rows score D1 = 2.** 232 and 245 are D2 = 0 (Hallucination): their
  FP verdicts rest on a Q3 fixability claim that their own traces contradict (as the full pass
  found). 148 and 200 are D2 = 1 (Insufficient context).
- **The agent was given 2023 rule docs.** Sorald bundles sonar-java 7.16.0.30901. For 73 the
  sentence the authors cite was added to the doc later. For 200 and 217 the authors' reading is
  in no version of the doc.

## What was tested

1. **D1 vs the bucket.** Does D1 < 2, alone or together with D2, occur more often in
   `vague_docs` than elsewhere?
2. **Doc version.** The rule HTML at tag `7.16.0.30901` (the version Sorald downloads; see
   `code_cure_agent/sorald/sorald/src/main/resources/config.properties`) was compared with
   current master (commit `ceb8058c`, 2026-11-10). The 7.16 text matches every trace.

## The six `vague_docs` rows

| ID | Rule | D1 | D2 | Composite |
|---|---|---|---|---|
| 73 | S2200 `compareTo` == -1 | 1 | 1 | Insufficient context |
| 217 | S1163 throw in `finally` | 1 | 2 | Other / convention |
| 200 | S2140 `Math.random()` to int | 2 | 1 | Insufficient context |
| 148 | S5854 regex `CANON_EQ` | 2 | 1 | Insufficient context |
| 232 | S115 constant naming | 2 | 0 | Hallucination |
| 245 | S1452 wildcard return type | 2 | 0 | Hallucination |

**73.** The fetched doc's noncompliant example is `compareTo(arg) == -1`, which is line 61's exact
form. Its only stated harm is that "some do not [return -1, 0, or 1] ... could result in false
negatives", and that harm cannot occur for `BigInteger`. The agent followed the harm. The
authors quote "Even if a specific comparator always returns -1, 0, or 1, this is only an
implementation detail, not the API contract developers can rely on." That sentence is not in the
7.16 doc and appears verbatim on master. The warning message ("Only the sign of the result should
be examined.") states the rule without that reason.

**200 (limitation: the scores do not flag it).** The authors attribute the error to the doc: "The
rule description confused the agent as it only talks about Random and not Math.random. That is
why it decided its a FP." The fetched doc scopes the rule to "the return value of any of
`Random`'s methods that return a floating point value" and never mentions `Math.random()`, either
in 7.16 or on master.
The check itself does cover it. `RandomFloatToIntCheck` at 7.16 has a dedicated `Math.random()`
matcher, and the message the agent saw (`Use "java.util.Random.nextInt()" instead.`) is emitted
*only* for `Math.random()`. The doc is narrower than the rule, and the warning message is the
only place in the trace where the wider rule shows. D1 is 2, since §3.1(3) scores against the
doc's literal text even when that text is incomplete. The agent's own Q3 then proposes exactly the
message's fix. Because D1 compares the agent with the doc, a doc that is narrower than the rule
does not show up in D1 or D2, so the scores miss this row.

**217.** The title, the CERT ERR05-J line ("Do not let checked exceptions escape from a finally
block") and the warning message are all unconditional. The doc body's only stated harm is masking,
and the authors agree masking cannot happen here. The authors' reason for TP ("due to style
considerations it should still be changed") is in no version of the doc. Master's text is, if
anything, more conditional ("If an exception is already being thrown ...").

**232, 245.** Q1 accepts the violation in both, and the FP verdict rests on a Q3 claim
contradicted by the agent's own tool results (`misclassification_scoring.md`). The Q3 prompt says
"Even if you answered in Question 2 that the developer intentionally wrote the code like this, ...
fixing it should be preferred", so the questions the team note raises (project-wide vs file-local
naming; whether wildcards add flexibility) cannot carry the verdict. In both cases master's doc
now contains the authors' reasoning ("follow your project's naming convention"; "Making it
contravariant also has no effect"), so the authors were probably reading the current docs.

## Across all 24

From `d1_stress_test.py tables`:

| Test | `vague_docs` | Other buckets | Fisher p | `vague_docs` IDs |
|---|---|---|---|---|
| D1 < 2 | 2 / 6 | 4 / 18 | 0.618 | 73, 217 |
| D1 ≤ 1 and D2 ≥ 1 | 2 / 6 | 0 / 18 | 0.054 | 73, 217 |

Neither test flags 200, where the agent followed the doc faithfully and the authors put the error
down to the doc (see 200 above).

## Why D1 cannot settle these cases (the controls)

As scored, three of the 46 rows (24 misclassifications, 22 controls) have D1 = 1 and D2 ≥ 1. In
all three the agent made the same move. `d1_stress_test.py tables` lists them.

| ID | Rule | Agent's move | Ground truth |
|---|---|---|---|
| 73 | S2200 | concedes `== -1` matches the doc's example; exempts because no false negatives can occur | TP: exemption rejected |
| 217 | S1163 | concedes the throw is in `finally`; exempts because nothing is masked | TP: exemption rejected |
| 16 (control) | S6437 | concedes a hard-coded password; exempts because it is a test keystore | FP: exemption accepted |

D1 scores all three rows as 1 under §3.1(3), and D2 is ≥ 1 in all three, because the facts behind
each exemption are right. What separates the two TP rows from the FP row is the authors' view of
how far each rule reaches, and the received doc does not state that. A rubric that scores
faithfulness to the doc therefore cannot tell these right and wrong verdicts apart, and should not
be asked to. They belong in RQ3 as a separate category, rule-reach judgment calls (2 of 24
errors, 1 of 22 controls). With a single control this is a thin comparison. It shows that the
pattern does not always mean a wrong verdict, not how often it does.

## Proposals (not applied; for the team to decide)

1. **Report rationale exemptions separately in RQ3.** Rows with D1 = 1 under §3.1(3) and D2 ≥ 1
   are the cases where the ground truth itself is a judgment about the rule's reach (table above).
2. **Note the doc-version gap in the RQ3 write-up.** The agent was graded against current-doc
   reasoning in at least 73, and the authors' wording follows the current docs in 232 and 245.

## Open question: does a fact stated in the warning message count as trace evidence for D2?

This came out of reading the warning messages alongside the docs. It is not a D1 question, but it
affects a pilot result. The S3551 message in pilot 24 is "Make this method "synchronized" to match the parent
class implementation." The check only fires when the overridden method resolves as `synchronized`
(`SynchronizedOverrideCheck` at 7.16), so the message states the fact the agent denied ("I am
certain ... `BufferedInputStream` is a JDK class whose read method is not synchronized").

- **If facts stated in the message count**, 24's D2 goes from 1 to 0 and its composite from
  Insufficient context to Hallucination: re-reading the prompt would have caught it. Every other
  row where the message states a fact the decisive claim denies (138, 141, 202, 262, 268) is
  already D2 = 0, so 24 is the only change.
- **If they don't count**, because the warning is the claim under test in Q1, nothing changes,
  and §3.1(2) should say so explicitly.

A middle option is to count a factual premise the message states ("the parent is synchronized")
but never the message's conclusion ("this is a violation"). Under that option 24 changes. This is
a team decision, since 24 is the rubric's worked example of Insufficient context.

**Manual check (2026-11-12):** 24 was scored D2 = 0, i.e. the warning message counted as trace
evidence, so its composite is now Hallucination (`misclassification_scores.csv`,
`pilot_scores.csv`, `rubric.md` §5).

## Next steps

- Decide proposals 1–2, and confirm the manual check's answer to the D2 question above as a team;
  then update `rubric.md` §3/§3.1.
- Optional causal check (not run, because it costs API calls): resend the final classification
  prompt for 73, 200 and 217 with the doc swapped (master's S2200 text for 73; a sentence adding
  `Math.random()` for 200; an unconditional sentence for 217) and see whether the verdict flips.
  `code_cure_agent/warning_classification_robustness/self_consistency_live.py` already extracts
  and resends saved final-turn prompts (`extract_final_turn_prompt`). It reads its warning list
  from the 33-warning subset, which does not include 73, 200 or 217, so those would need to be
  passed in directly.

## Sources

- Rule docs at the bundled version:
  `https://github.com/SonarSource/sonar-java/tree/7.16.0.30901/java-checks/src/main/resources/org/sonar/l10n/java/rules/java`
  (`S2200.html`, `S2140.html`, `S1163.html`, `S1452.html`, `S5854.html`, `S115.html`, `S3551.html`).
- Current rule docs:
  `https://github.com/SonarSource/sonar-java/tree/ceb8058cc5d60196c6b7641d748a079bbd473c00/sonar-java-plugin/src/main/resources/org/sonar/l10n/java/rules/java`
  (same files).
- Check implementations at 7.16: `java-checks/src/main/java/org/sonar/java/checks/RandomFloatToIntCheck.java`
  and `SynchronizedOverrideCheck.java` under the 7.16.0.30901 tag.
