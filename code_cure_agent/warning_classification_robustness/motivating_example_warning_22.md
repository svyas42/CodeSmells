# Motivating Example: Warning #22 (self-consistency)

Built for the professor's request for "one concrete motivating example that
consistency matters" (per his reply after the proposal presentation). This is
not a new finding — it is the clearest, most directly citable case already
sitting in our own data, reframed for the self-consistency story.

## The warning

- `instanceID` 22, project `elasticsearch-maven-plugin`, rule `S2274`
  (`"Object.wait(...)" and "Condition.await(...)" should be called inside a
  "while" loop`), `ExecutionLock.java` line 31.
- Ground truth: **TP** (should be fixed). CodeCureAgent's original run
  classified it **FP** (should not be fixed) — this is one of our 11
  hallucination cases.
- Source (`team_shared/Retracing/teammate_warning_subset.csv`, row
  `instanceID=22`):
  - `author_explanation`: *"It can be fixed by adding a while(true){} around
    the lock.wait(). This is actually needed for correct functionality of
    the code. The agent missed this. **(in a rerun it did classify correctly
    and fix it)**."*
  - `our_label_rationale`: *"Agent agreed wait() is not in a while loop (Q1)
    then claimed wrapping it would break blocking behavior. Authors note a
    rerun classified it correctly. Contradicts the standard fix implied by
    the gathered code."*

## Why this is the motivating example

The CodeCureAgent paper authors themselves observed that **a second,
independent run of the exact same warning — same code, same rule, same
model — produced a different, correct verdict.** Nothing about the warning
changed between the two runs. Only the model's own non-determinism did.

That means the single-shot verdict reported for this warning in the
published evaluation was sitting on a knife's edge: ask once, get a
hallucinated FP that lets a real concurrency bug (missing `while` loop around
`wait()`) ship unfixed; ask again, get the correct TP. A trust-focused
pipeline that only ever asks once has no way to tell which side of that edge
it landed on for any given warning — which is exactly the gap self-consistency
checking is meant to close.

## What our own experiments add

We replayed the exact final-turn prompt the agent saw right before its verdict on warning 22 (same code, rule documentation and its own recorded answers to Q1-Q3) to `gpt-4.1-mini-2025-04-14` at temperature 0, the agent's own setting:

| Run | Verdicts |
|---|---|
| Original agent (paper) | FP |
| Paper authors' full rerun | correct (TP), per their note |
| Experiment 1: identical final prompt, 5 repeats | FP, FP, FP, FP, FP |
| Experiment 2: lexical paraphrase of Q1-Q3, 3 repeats | FP, FP, FP |
| Experiment 2: restructured paraphrase of Q1-Q3, 3 repeats | FP, FP, FP |

**11 out of 11 fixed-context replays gave the same wrong FP.** Yet a full rerun of the agent got it right.

The difference is what each rerun repeats. The authors' rerun repeated the whole agent: reading code, gathering evidence, and answering Q1-Q3. Ours kept all of that fixed and repeated only the final decision. In the original trace the agent had already answered Q3 with "No, the rule violation cannot be fixed without breaking important functionality", claiming a `while` loop would change the blocking behaviour. Given that answer, FP is the coherent verdict, and the model gives it every time.

So the instability that makes #22 a hallucination is **upstream**, in how the agent gathers evidence and answers the questions, not in the final verdict. That is exactly what the RQ2 results show across all 11 hallucinations (see `RQ2_WRITEUP.md`).

## Slide-ready version

**Title:** Same warning, different verdicts: where does the instability live?

**Left: the story**
- Warning #22: `wait()` not inside a `while` loop, a real concurrency bug (ground truth TP).
- Original CodeCureAgent run: **FP**, so the bug ships unfixed.
- Paper authors' rerun of the same warning: **correct**.
- Asking once can land on either side of a real bug.

**Right: what we found**
- Replaying only the final decision, with the original context: **FP in 11 of 11 calls** (5 identical, 6 paraphrased).
- The agent had already answered Q3 "cannot be fixed without breaking functionality", which locks in FP.
- The flip happens upstream, in evidence gathering and question answering.

**Takeaway line:** *A single-shot verdict isn't trustworthy, but re-asking the final question won't catch it. Consistency checks need to resample the earlier steps.*

**Speaker notes (about 30 seconds):** "Bowen asked for one concrete example of why consistency matters. Warning 22 is a real concurrency bug that CodeCureAgent dismissed as a false positive, yet the paper's own authors note a rerun got it right. So the same warning can get different verdicts. We then asked where that variability comes from. Holding the agent's gathered context fixed and re-asking the final decision 11 times, it said FP every time, because it had already convinced itself in Q3 that the fix would break functionality. So the instability is in the earlier steps, and that's where a consistency check would need to look."
