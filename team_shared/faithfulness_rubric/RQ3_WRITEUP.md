# RQ3: Explanation Faithfulness of CodeCureAgent's Classifications

*Person C. As of 2026-11-13.*

**Data.**
- `misclassification_scores.csv`: the 24 misclassifications.
- `control_scores_manual_scoring.csv`: the 22 sound controls.
- Ground truth and buckets come from `team_shared/Retracing/all_24_misclassifications.csv` and
  `teammate_warning_subset.csv`.

**Rubric.** `rubric.md` (§3 dimensions, §3.1 conventions, §4 composite).

**Supporting write-ups.** `misclassification_scoring.md`, `bucket_crosscheck.md` and
`d1_stress_test.md`.

## Question and design

RQ3 asks two things, as scoped in `team_shared/REMAINING_TASKS.md`:
1. How does the rubric's faithfulness composite label relate to the ground truth?
2. How often does it agree with the team's existing `error_bucket` column?

The rubric separates faithfulness from correctness (`rubric.md` §1). A classification can be:
- **faithful and correct**;
- **faithful and wrong**, when the agent "never had access to the one fact that would have
  changed the verdict";
- **unfaithful**, when "the rationale contradicts something already present in the agent's own
  trace".

**Instances (46).**

| Set | n | Ground truth | Scores |
|---|---|---|---|
| Misclassifications | 24 | agent verdict ≠ `true_label` (all `classification_correct = no`); 19 agent FP / true TP, 5 agent TP / true FP | `misclassification_scores.csv` |
| Sound controls | 22 (11 sound-TP, 11 sound-FP) | agent verdict = `true_label` (all `classification_correct = yes`) | `control_scores_manual_scoring.csv` |

**Where the ground truth comes from.** The authors' manual inspection of 291 warnings, one per
distinct rule: 267 sound and 24 not sound (`Retracing/Sep16_Consultant_Briefing.md` §1). The 22
controls are "correctly classified controls from the same 291 inspected warnings (11 sound TP,
11 sound FP)" (briefing §5). The briefing does not say how the 22 were picked.

**Where `error_bucket` comes from.** It is the team's reconstruction, not a label the authors
published. "The authors also do not publish *which* 11 of the 24 are the hallucination cases.
The IDs below are our reconstruction from their free-text inspection notes plus the agent's
classification traces" (briefing §2).
- The paper's §4.5.4 split is 11 hallucination, 11 insufficient context (9 documentation, 2
  shallow context) and 2 other (briefing §2).
- The team's buckets are 11 `hallucination`, 2 `shallow_context`, 6 `vague_docs` and 5 `other`
  (briefing §3).

**Scoring.** Each instance gets three scores (`rubric.md` §3):
- **D1, rule-text faithfulness (0–2):** does the agent's description of the rule match the doc
  it fetched?
- **D2, evidence grounding (0–2):** is each decisive claim backed by the trace? 0 means the claim
  contradicts the trace.
- **D3, outcome correctness:** does the verdict match `true_label`? (Match / Mismatch)

The composite label (§4) then follows mechanically:
- D2 = 0 and Mismatch → **Hallucination**;
- D2 ≥ 1 and Mismatch → **Insufficient context**;
- D2 = 2, Mismatch and a dispute about rule scope → **Other / convention**;
- Match → **Sound**.

The conventions in §3.1 settle the calls the definitions left open.

**Who scored what.**
- **Misclassifications.**
  - Three pilot instances were scored first (`rubric.md` §5).
  - The other 21 were drafted with an AI assistant (Claude) on 2026-11-08 (`scored_in` column).
  - A manual check on 2026-11-12 changed four of the 24: 22, 24, 202 and 268
    (`misclassification_scoring.md`, "Updated" line).
- **Controls.**
  - Drafted by Claude on 2026-11-09 (`control_scores_llm_draft.csv`), then manually checked.
  - The check changed two scores: control 10 (D1 1 → 0) and control 77 (D2 2 → 1). The reasons
    are recorded in each row's evidence column.
- **Quote check.** `control_scoring_kit.py verify` confirms that every decisive-claim quote
  appears verbatim in its trace, for both files.

## Results

### 1. Composite label vs ground truth

| Ground truth | Hallucination | Insufficient context | Other / convention | Sound |
|---|---|---|---|---|
| Misclassified (24) | 15 | 6 | 3 | 0 |
| Correct (22) | 0 | 0 | 0 | 22 |

**The composite matches the ground truth on every row, but only because of how it is built.**
D3 is the comparison with `true_label`, and §4 gives Sound to every Match and an error label to
every Mismatch. So this table is not an independent test of the ground truth. What the composite
adds is how it splits the 24 errors: 15 Hallucination, 6 Insufficient context and 3 Other /
convention.

- **Hallucination (15):** 24, 42, 48, 62, 138, 141, 178, 201, 202, 232, 245, 262, 268, 285, 286.
- **Insufficient context (6):** 4, 22, 73, 115, 148, 200.
- **Other / convention (3):** 169, 217, 259.

**D1 and D2 are the dimensions not derived from the ground truth.** Their distributions:

| Ground truth | D2 = 0 | D2 = 1 | D2 = 2 | D1 = 0 | D1 = 1 | D1 = 2 |
|---|---|---|---|---|---|---|
| Misclassified (24) | 15 | 6 | 3 | 1 | 5 | 18 |
| Correct (22) | 2 | 5 | 15 | 1 | 1 | 20 |

- **D2 = 0 (a decisive claim contradicts the trace)** occurs in 15 of 24 misclassifications and 2
  of 22 controls. D2 = 2 occurs in 3 of 24 and 15 of 22.
- **D1 < 2** occurs in 6 of 24 misclassifications and 2 of 22 controls.
- **No significance test is reported.** The scores were not blind to the ground truth:
  `rubric.md` §2 lists `true_label` among the inputs for every instance. The 21 non-pilot
  misclassifications were also scored with `error_bucket` visible (`misclassification_scoring.md`).
- **Correct verdicts with D2 = 0.** Controls 51 (sound-TP) and 52 (sound-FP) have the right
  verdict and D2 = 0. Under §1 they are unfaithful but correct. §4 labels them Sound "regardless
  of D1/D2", so only D2 shows the problem.
- **Error direction.** All 11 bucket-`hallucination` rows are FP-direction (agent FP, true TP).
  Of the rubric's 15 Hallucination rows, 14 are FP-direction and one, 48 (agent TP, true FP), is
  TP-direction. 48 is marked borderline (CSV `borderline`). All 5 TP-direction misclassifications
  are in the `other` bucket.
- **Q3 as the deciding answer.** In 6 of the 15 Hallucination rows (62, 178, 232, 245, 285, 286),
  the decisive claim is the Q3 answer (CSV `decisive_answer = Q3`). In each, Q1 answers "Yes" and
  Q3 answers "No, the rule violation cannot be fixed without breaking important functionality".

### 2. Agreement with the existing `error_bucket`

**Mapping.** §4 does not define one, so this uses §3.1(5): `hallucination` → Hallucination;
`shallow_context` and `vague_docs` → Insufficient context; `other` → Other / convention. For the
controls, `control` → Sound.

| `error_bucket` | Hallucination | Insufficient context | Other / convention | Sound | Agree |
|---|---|---|---|---|---|
| `hallucination` (11) | **10** | 1 | | | 10/11 |
| `shallow_context` (2) | 2 | **0** | | | 0/2 |
| `vague_docs` (6) | 2 | **3** | 1 | | 3/6 |
| `other` (5) | 1 | 2 | **2** | | 2/5 |
| `control` (22) | | | | **22** | 22/22 |

- **Misclassifications: 15 of 24 agree (62.5%).**
- **All 46 rows: 37 of 46 (80.4%).** But the 22 control agreements come from the same
  correctness label on both sides, so they add no information about faithfulness. The team's
  33-warning subset agrees on 32 of 33; the only disagreement is 22.
- **The 9 disagreements fall into two kinds** (`bucket_crosscheck.md`; trace evidence for each in
  `misclassification_scores.csv`):
  - **Six are about whether the trace contradicts the decisive claim.** The rubric labels 24, 42,
    48, 232 and 245 Hallucination where the bucket does not, and labels 22 Insufficient context
    where the bucket says `hallucination`.
  - **Three come from category definitions** (4, 115, 217). The rubric's Other / convention
    requires D2 = 2 (§3.1(4)), which is narrower than the team's `other` bucket. And 217's team
    note describes a dispute about rule scope, which the §3.1(5) mapping sends to Insufficient
    context.
- **Hallucination count.** If the team adopts the rubric's labels, the count across the 24 goes
  from 11 to 15: 24, 42, 48, 232 and 245 come in, and 22 goes out.
- **The two definitions of hallucination.** The bucket's operational test (briefing §3): "A case
  is hallucination if the decisive fact was already in the trace (source the agent read, rule
  text it fetched, or its own earlier answer) and the final TP/FP label contradicts that fact."
  The rubric's D2 = 0: "A decisive claim directly contradicts a tool output already present in
  the same trace (self-contradiction), or ignores the simplest reading of code it just quoted"
  (`rubric.md` §3). 10 of the 11 bucket-`hallucination` rows have D2 = 0; the exception is 22
  (D2 = 1).

### 3. How the open calls would change these numbers

Three scores depend on calls that are still open: the team decision on whether facts in the
warning message count as trace evidence (24; `d1_stress_test.md`), and the two borderline rows
(48, 245; CSV `borderline`). The effect of each changing to D2 = 1:

| Row | Label becomes | Agreement with bucket | Hallucination count |
|---|---|---|---|
| 24 | Insufficient context | +1 (matches `shallow_context`) | −1 |
| 48 | Insufficient context | no change (still differs from `other`) | −1 |
| 245 | Insufficient context | +1 (matches `vague_docs`) | −1 |

So agreement on the misclassifications lies between 15 and 17 of 24, and the Hallucination
count between 12 and 15, depending on these calls. `bucket_crosscheck.md` gives a "changes if"
line for each of the 9 disagreements.

### 4. What D1 adds

From `d1_stress_test.md`, using the 6 `vague_docs` rows against the other 18 misclassifications:
- **D1 alone does not separate `vague_docs`.** D1 < 2 in 2 of 6 `vague_docs` rows vs 4 of 18
  others.
- **Combined with D2, it separates them only partly.** D1 ≤ 1 with D2 ≥ 1 flags 73 and 217: 2 of
  6 vs 0 of 18.
- **200 is not flagged.** The authors attribute the error to the doc ("The rule description
  confused the agent as it only talks about Random and not Math.random"). The agent's reading of
  that doc scores D1 = 2, because D1 compares the agent with the fetched doc (§3.1(3)).
- **One control shows the same pattern.** Control 16 is the only control with D1 = 1. It is
  scored under the same convention as 73 and 217 (§3.1(3)): the agent exempts the case because
  the harm the doc describes does not apply. Its true label is FP. The only other control with
  D1 < 2 is 10, scored D1 = 0 for "misstating the doc's condition" (§3.1(3)); the draft had
  D1 = 1. The doc says the rule "raises an issue when `clone` is overridden, whether or not
  `Cloneable` is implemented"; the agent restates the rule's problem as "overriding clone() in a
  problematic way" (CSV evidence column).

## Summary

- **Against the ground truth,** the composite label matches on all 46 rows, because D3 is the
  ground-truth comparison. The informative part is the split of the 24 errors: 15
  Hallucination, 6 Insufficient context, 3 Other / convention.
- **D2 = 0** occurs in 15 of 24 misclassifications and 2 of 22 controls. The scores were not blind
  to the ground truth.
- **Against the team's `error_bucket`,** the composite agrees on 15 of 24 misclassifications
  (62.5%). With the open calls resolved one way or the other, that figure would be 15 to 17. Of
  the 9 disagreements, 6 are about trace evidence and 3 about category definitions.
- **If the rubric's labels are adopted,** the hallucination set grows from 11 to 15 rows. One of
  the 15 (48, borderline) is TP-direction.

## Limitations

- **Not blind.** Scorers saw `true_label` for every row (`rubric.md` §2) and `error_bucket` for
  the 21 non-pilot misclassifications.
- **Drafting and checking.** Scores were drafted with an AI assistant and checked by one person.
  The borderline rows need a second rater: 48 and 245 among the misclassifications, and 1, 2, 9,
  51, 52 and 204 among the controls (CSV `borderline`).
- **The mapping is an assumption.** The bucket-to-label mapping in §3.1(5) is the rubric's own
  assumption; 3 of the 9 disagreements (4, 115, 217) depend on it.
- **`error_bucket` is a reconstruction.** It is the team's, not the authors' (briefing §2–§3). The
  agreement rate measures agreement between two team-built labelings of the authors' notes and
  the traces.
- **Small sample.** n = 24 misclassifications and 22 controls. The briefing does not say how the
  22 controls were chosen from the 267 sound warnings.
- **Known gap.** No dimension checks whether the verdict agrees with the agent's own rationale.
  259 reasons that the call "must remain as is" and still outputs TP. It scores D1 = D2 = 2 and
  falls back to Other / convention (`rubric.md` §3.1).
- **Rule-doc version.** The agent fetched rule docs from sonar-java 7.16.0.30901, the version in
  `code_cure_agent/sorald/sorald/src/main/resources/config.properties`; `d1_stress_test.md`
  reports that the 7.16 text matches every trace. For 73 the sentence the
  authors quote ("only an implementation detail") does not appear in the agent's trace
  (`misclassification_scoring.md`, finding 1).
