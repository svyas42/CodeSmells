# Reproducing CodeCureAgent Classification Errors and Isolating Hallucination Cases

**Course:** Trustworthy AI for Software Engineering (TAI4SE), Fall 2026  
**Consultant session:** Wednesday, 16 September 2026  
**Project:** Improving Trust in LLM-Based Static Analysis Warning Classification via Self-Consistency and Self-Validation  
**Anchor paper:** Pascal Joos, Islem Bouzenia, and Michael Pradel. 2026. CodeCureAgent: Automatic Classification and Repair of Static Analysis Warnings. *Proc. ACM Softw. Eng.* 3, FSE, Article FSE133. https://doi.org/10.1145/3808140

This note summarizes what we have completed before the first consultant meeting: a no-cost reproduction of the published evaluation, recovery of the 24 misclassified warnings, and a trace-based reconstruction of the hallucination subset that motivates the rest of the project.

---

## 1. Reproduction

CodeCureAgent ships experiment logs for 1,000 SonarQube warnings. We regenerated the evaluation tables from those logs using the authors’ scripts, calling the model and re-running the agent.

| Quantity | Paper | Our replay |
|---|---|---|
| Warnings | 1,000 | 1,000 |
| Plausible fixes | 968 / 1,000 (96.80%) | 968 / 1,000 (96.80%) |
| Warning types | 877 code smell, 92 bug, 19 security hotspot, 12 vulnerability | identical |
| Agent TP / FP | 696 / 304 | 696 / 304 |

Classification *soundness* is not produced by log replay. It comes from the authors’ manual inspection of 291 warnings (one per distinct rule). On that inspected set they report **267 / 291 sound (91.75%)** and **24 / 291 misclassified (8.2%)**: 19 wrongly labeled false positive, 5 wrongly labeled true positive. We recover the same 24 rows from their released inspection spreadsheet.

---

## 2. Why hallucination is the right next measurement

Section 4.5.4 attributes the 24 errors to three causes:

1. **LLM hallucination (11 / 24)** — the model ignores available context and issues a verdict that contradicts evidence it already gathered.  
2. **Insufficient context (11 / 24)** — imprecise rule documentation (9) or shallow collected context (2).  
3. **Other (2 / 24)** — the developer follows a convention the model does not accept.

The paper never tests whether a classification is stable under repetition, and it never checks a verdict against the evidence already in the trace. Repair has a three-step change approver; classification does not. That asymmetry is the gap we propose to measure.

The authors also do not publish *which* 11 of the 24 are the hallucination cases. The IDs below are our reconstruction from their free-text inspection notes plus the agent’s classification traces.

---

## 3. Reconstructing the 11 hallucination cases

For each of the 24 misclassifications we read (a) the authors’ inspection note, (b) the agent’s Q1–Q3 answers and final verdict, and (c) the prompt history when the verdict appeared to contradict gathered code.

**Operational test.** A case is hallucination if the decisive fact was already in the trace (source the agent read, rule text it fetched, or its own earlier answer) and the final TP/FP label contradicts that fact.

Under that test we obtain **11 hallucination cases**:

| ID | Project | Rule | Agent | Authors |
|---|---|---|---|---|
| 22 | elasticsearch-maven-plugin | S2274 | FP | TP |
| 62 | obfuscator | S4790 | FP | TP |
| 138 | jts | S1905 | FP | TP |
| 141 | protostuff | S3878 | FP | TP |
| 178 | Vitro | S112 | FP | TP |
| 201 | protostuff | S1854 | FP | TP |
| 202 | geometry-api-java | S2589 | FP | TP |
| 262 | Vitro | S3973 | FP | TP |
| 268 | simplenlg | S6019 | FP | TP |
| 285 | openhtmltopdf | S1219 | FP | TP |
| 286 | geometry-api-java | S1226 | FP | TP |

All 11 are wrong false positives: a real warning would have been suppressed. Two of them (141, 262) are named as hallucination in the authors’ own notes.

The remaining 13 we did **not** force into the paper’s 9 + 2 split. Our reading is 2 shallow-context, 6 documentation-scope disagreements, and 5 convention or test-resource cases. That is a limitation of reconstructing a qualitative codebook the authors did not release. We keep those 13 out of the hallucination evaluation set so a self-check against *gathered evidence* is not scored on failures it cannot fix (vague rule text, missing JDK sources, intentional project conventions).

---

## 4. Two illustrative traces

**Warning 262 (Vitro, S3973).** The rule requires indentation of a single-line conditional body. The authors state that the indentation problem is present. The agent’s Q1 answer asserts that the code “uses proper indentation” and therefore classifies FP. The model did not lack the file; it described the opposite of what the warning and the source show.

**Warning 141 (protostuff, S3878).** The history shows the agent reading `Arrays.asList(new Float[] { … })` at the warning line, then concluding that `asList` is a custom method taking a single `Object` and that the array creation is therefore necessary. `java.util.Arrays.asList` is varargs. The contradiction is with the call site the agent had already opened.

A third inspected case, warning 22 (`Object.wait` not inside a `while` loop), is annotated by the authors as classified correctly on a *rerun*. That is direct, if anecdotal, evidence that classification is not always stable under repetition.

---

## 5. Evaluation design from this subset

We will measure trust mechanisms on:

- the **11 hallucination warnings** (can a second look catch a verdict that already contradicts its own evidence?); and  
- **22 correctly classified controls** from the same 291 inspected warnings (11 sound TP, 11 sound FP), so a mechanism is not credited if it also flips labels that were already right.

Self-consistency (repeated and paraphrased queries) and a self-validation / self-critique step are the two interventions we intend to prototype next. We are not proposing to re-run the 1,000-warning repair pipeline.

---

## 6. Status and questions for the meeting

**Done.** Log-level reproduction of the published effectiveness numbers; recovery of the 24 misclassifications; a documented hallucination subset with traces.

**Not yet done.** Repeated classification-sub-agent queries; an explanation-faithfulness rubric; an implemented self-validation hook. Those are the next workstreams.

Questions we would like advice on:

1. Is reconstructing the 11 IDs from traces an acceptable stand-in, given that the paper reports only counts?  
2. For a course-scale study, is 11 hallucination cases plus 22 controls a reasonable sample, or should we scale into the remaining inspected warnings even though they are not hallucination-labeled?  
3. Should self-validation be applied to every warning, or only when a consistency or faithfulness check is already low?
