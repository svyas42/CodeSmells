# Faithfulness Scores: All 24 Misclassifications

**As of:** 2026-11-08. This covers the first Person C task in `team_shared/REMAINING_TASKS.md`
(score the remaining 21 of the 24 misclassifications).
**Updated:** 2026-11-12. The manual check changed 22 (D2 0 → 1), 24 (D2 1 → 0), 202 (D1 1 → 0)
and 268 (D1 0 → 1). The numbers and tables below include those changes.
**Data:** `misclassification_scores.csv`. It has all 24 rows: the 3 pilot rows copied unchanged
from `pilot_scores.csv` plus 21 new ones, with the same columns and four extra columns
(`decisive_answer`, `borderline`, `secondary_issues`, `scored_in`).
**Rubric:** `rubric.md` §3, plus the scoring conventions in §3.1 that were added during this pass.

**Provenance and caveats.** The first-pass scores for the 21 new instances were drafted with an
AI assistant (Claude) working from the saved traces. A script checks that every
`decisive_claim_quote` appears verbatim in that instance's `*_prompt_history` or
`*_classification_result` file. The scores still need human review before they are reported
in RQ3, and the two borderline rows (48, 245) should get a second rater. Unlike the pilot,
this pass was **not blind** to the existing `error_bucket` or the team's notes, because both
were visible while scoring.

---

## Headline

- **Composite labels:** 15 Hallucination, 6 Insufficient context, 3 Other / convention.
  D3 = Mismatch for all 24, since every row is a misclassification.
- **Agreement with the existing `error_bucket`:** 15 / 24 (63%) under the mapping in §3.1(5).
  By bucket: `hallucination` 10/11, `shallow_context` 0/2, `vague_docs` 3/6, `other` 2/5.
- **D2 is doing nearly all of the discriminating**, as in the pilot (D2 = 0 for 15,
  1 for 6, 2 for 3).
- **D1 does not single out `vague_docs`.** D1 < 2 in 2/6 `vague_docs` rows (73, 217) and 4/18
  of the rest (42, 201, 202, 268). See finding 4 below.
- **The most common hallucination is a false "can't be fixed" claim.** In 6 of the 15
  Hallucination cases (62, 178, 232, 245, 285, 286), Q1 accepts the violation and the FP
  verdict rests on a Q3 unfixability claim that the agent's own trace contradicts: its own
  `find_references` / search results, or the fetched doc's compliant solution. This is
  relevant to RQ4, because a self-validation check aimed at Q3 claims would cover 6 of these
  15 cases.

## Scores

| ID | Rule | Existing bucket | D1 | D2 | Composite | Matches bucket |
|---|---|---|---|---|---|---|
| 4 | S1128 unnecessary imports | other | 2 | 1 | Insufficient context | **no** |
| 22 | S2274 `wait()` outside loop | hallucination | 2 | 1 | Insufficient context | **no** (pilot) |
| 24 | S3551 unsynchronized override | shallow_context | 2 | 0 | Hallucination | **no** (pilot) |
| 42 | S1168 return empty collection | shallow_context | 1 | 0 | Hallucination | **no** |
| 48 | S2159 silly equality check | other | 2 | 0 ‡ | Hallucination | **no** |
| 62 | S4790 weak hash (MD5) | hallucination | 2 | 0 | Hallucination | yes |
| 73 | S2200 `compareTo` == -1 | vague_docs | 1 | 1 | Insufficient context | yes |
| 115 | S1598 package vs directory | other | 2 | 1 | Insufficient context | **no** |
| 138 | S1905 redundant cast | hallucination | 2 | 0 | Hallucination | yes |
| 141 | S3878 array for varargs | hallucination | 2 | 0 | Hallucination | yes (pilot) |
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

‡ Borderline between D2 = 0 and D2 = 1; needs a second rater (see below).
† Rubric gap: the verdict contradicts the agent's own rationale, and no dimension measures that (`rubric.md` §3.1).

Per-row evidence (the decisive quote and the trace evidence that contradicts it or is missing)
is in the CSV.

## Disagreements with the existing bucket

Following rubric §4, each disagreement is written up rather than resolved here. For each row
the "flips if" line names the call that would bring the two labels into agreement.

**Bucket → Hallucination (rubric is stricter than the bucket)**

- **42 (`shallow_context`).** The team note says the needed caller/API context "was not
  gathered". It was gathered. The agent's Step 3 `find_definition(ListResult)` returned
  `public T first() { return value().isEmpty() ? null : value().get(0); }`, a public method
  that throws a NullPointerException when `value()` returns null. The agent then answered
  that "callers do not receive null collections". This is the case §4 anticipated: a
  `shallow_context` row that is actually a self-contradiction. *Flips if:* the team decides
  that reading `first()` without noticing it doesn't count as having the context.
- **232 (`vague_docs`).** The team note concerns project-wide vs file-local naming
  conventions, but the verdict doesn't rest on that question. Q1 accepts the violation, and FP
  rests on Q3's claim that the public constants are "likely referenced externally". The
  agent's own three `find_references` calls returned only in-file references, and the class
  is package-private. *Flips if:* the convention question is treated as the real cause,
  which the trace doesn't support.
- **245 (`vague_docs`, borderline).** Q1 accepts the violation, and FP rests on Q3 claiming
  that changing to a concrete type "would break this functionality and require extensive
  changes". The agent's own search for `Fn1<Iterable<Object>` returned 23 test methods with
  `Fn1<Iterable<Object>, …>` return types: 15 are exactly
  `Fn1<Iterable<Object>, Iterable<Object>>`, one (`AllTest`) has a wildcard of its own, and two
  are in the same package. The agent dismissed them ("this one uses wildcards likely for a
  reason"). The team note itself says "borderline hallucination". *Flips if:* more weight goes
  to what the trace leaves open. The test's only trait is declared
  `Trait<Fn1<Iterable<?>, Iterable<?>>>`, and the trace does not show whether a concrete
  `Fn1<Iterable<Object>, Iterable<Object>>` would be accepted there.
- **48 (`other`, borderline).** The agent said there were "no comments or indications that
  this is intentional", having just quoted `CharValid`, `CharInvalid` and `CharInvalid2` side
  by side in `src/test/benchmarks/`. I scored that as ignoring the simplest reading of code
  it had quoted. The team note explicitly argues the opposite. *Flips if:* fixture naming is
  not accepted as in-trace evidence of intent, which gives D2 = 1 and Insufficient context.

**`other` → Insufficient context (mostly a mapping question)**

- **4 and 115.** Both files are under `src/test/resources/` (4 carries `@Generated`; 115 is in
  a `compileresult/` folder). The authors say both are resources that tests check generated or
  compiled output against. The agent's Reason for 4 itself calls them "generated test resource
  files". In neither trace does any step read or search the test code that uses the file, and
  nothing in either trace contradicts the agent's claim. The fact that decides the verdict is
  in the author explanation, not the trace. That is D2 = 1 and Insufficient context, not a
  convention disagreement. The rubric's
  "Other / convention" (D2 = 2 *and* a dispute about rule scope) is narrower than the team's
  `other` bucket. *Flips if:* the team prefers to treat "resource files are exempt" as a
  convention rather than a fact.

**`vague_docs` → Other / convention (label name only)**

- **217.** The team note already says "Disagreement is about how far the rule reaches, not a
  contradicted fact", which is the rubric's definition of Other / convention. Only the bucket
  name differs.

**Pilot rows changed in the manual check (2026-11-12)**

- **22 (`hallucination`) → Insufficient context.** D2 = 1: the javadoc the agent read ("wait
  indefinitely. This method does not return.") and the fetched doc's spurious-wakeup example
  undercut the claim that a loop "would change the blocking behavior". But seeing that a loop
  needs no new state takes a step the trace does not state (a loop with no condition,
  `while(true)`); that fix comes from the author explanation, not the trace. *Flips if:* the
  javadoc and the doc are taken as negating the Q3 claim on their face (D2 = 0, Hallucination).
- **24 (`shallow_context`) → Hallucination.** D2 = 0: the warning message in the trace ("Make
  this method "synchronized" to match the parent class implementation.") states that the parent
  is synchronized, and the agent read it and assumed the opposite. *Flips if:* the team decides
  that facts stated in the warning message do not count as trace evidence (the open D2 question
  in `d1_stress_test.md`), which gives back D2 = 1 and Insufficient context.

If the team accepts the rubric's labels, the hallucination count across the 24 goes from 11 to
15: 42, 232, 245, 48 and 24 come in, and 22 goes out. All five that come in are cases where the
evidence contradicting the claim was already in the trace, so they are re-read-catchable in the
sense that matters for RQ2/RQ4.

## Other findings

1. **The ground truth for 73 cites rule text the agent never saw.** The author explanation
   quotes S2200's doc ("only an implementation detail, not the API contract developers can
   rely on"). That sentence appears zero times in the agent's trace; the
   `read_sonarqube_docu` text it received is an older, shorter version. The agent was
   faithful to the doc it was given. 245 is a weaker case of the same thing: its author note
   says the doc says wildcard return types "have no effect", but the fetched text only says
   "The use of wildcard types should be limited to method parameters." This matters for the
   `error_bucket` cross-check (Person C, task 4) and for any RQ3 claim about doc quality.
2. **`search_for_patterns` returns nothing whenever `include` is a specific path.** Across
   the 24 traces, all 12 calls with a path-scoped `include` came back
   "No search results found" or an error, and all 10 calls with a bare `*.java` glob returned
   results. In at least five traces (73, 115, 169, 178, 201) the searched-for text is visible
   in a file the agent had already read. The agent never noticed, and in 115 it used the empty
   results as evidence. A likely cause for directory globs, from
   `agent_core/commands/repository_reading_tools.py`: an `include` that isn't an existing file
   is passed to `grep --include`, and GNU grep matches that glob against base names only, so
   `dir/*.java` can never match. Why the single-file calls fail too was not determined from
   the code. **The team's current live scripts do not re-run this tool, but they reuse its
   output.** `self_consistency_live.py` (Experiment 1) resends each warning's saved final-turn
   prompt without executing any tools, and `self_critique.py`'s blind re-derivation extracts its
   evidence, `search_for_patterns` output included, from the saved `*_prompt_history` files. In
   both, the empty search results are part of the fixed context the model sees. Anything that
   re-runs the full agent would call the same `search_for_patterns` code again.
3. **202 never answered Q1–Q3.** The agent used its 19 steps hunting for `size()`'s
   implementation, and its result file contains only a forced Final Verdict and Reason.
4. **D1 cannot flag an incomplete doc, by construction.** In 200 and 148 (and in 73 for the
   decisive clause), the fetched doc is missing what the ground truth relies on, and the agent
   reads it faithfully, so D1 = 2. The D1 stress test on `vague_docs` (Person C, task 3,
   `d1_stress_test.md`) confirms that D1 alone does not separate the bucket.
5. **Some unfaithful claims don't set D2.** Under §3.1(1), unfaithful claims that don't carry
   the verdict are recorded in `secondary_issues` without changing D2. Examples: 217's Q3 says
   the code is unfixable when the throw could simply move into the `catch`; 42's and 148's Q3
   unfixability claims; and 169's proposed "fix", which leaves the flagged line unchanged.

## What this leaves for the other Person C tasks

- **Task 2 (22 sound controls):** not started. Use the §3.1 conventions as written, so
  the error and control scores stay comparable.
- **Task 3 (D1 on `vague_docs`):** all six `vague_docs` rows are now scored (above). See
  finding 4 on why D1 as currently defined is unlikely to separate them. Done on 2026-11-11 in
  `d1_stress_test.md`.
- **Task 4 (`error_bucket` cross-check):** the 24-misclassification half is written up
  above. The full 46-row cross-check, controls included, is in `bucket_crosscheck.md`
  (2026-11-13).
