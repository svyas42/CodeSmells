# Second rater (48, 245) and base-rate sample -- results

Follow-up to `FINAL_RECOMMENDATION.md`, running the two context-gathering items it left open
plus turning the "flag for human review" idea into real code instead of prose.

## 1. Second rater on instances 48 and 245

`bucket_crosscheck.md` flags both as borderline D2 calls and lists "a second rater for 48 and
245" as an open item. `second_rater_48_245.py` gives a fresh model the rubric's D2 definition,
the exact decisive claim, and the exact trace evidence already quoted in that doc -- no existing
score shown -- and asks it to call D2 independently. Live results in
`second_rater_48_245_results.json`.

Both came back **D2 = 1** (not the rubric's current D2 = 0):

- **48** (S2159, MutabilityDetector): "the naming convention ... does not explicitly confirm
  developer intent ... not directly contradicted ... the decisive claim is not self-contradicted
  by the trace." This matches the "Changes if" condition in `bucket_crosscheck.md`, so composite
  moves from Hallucination to **Insufficient context**. Note this still does not equal
  `error_bucket = other`'s mapped label (Other/convention, which needs D2 = 2) -- it resolves the
  Hallucination-vs-not question but leaves a smaller, different disagreement (Insufficient
  context vs. Other/convention).
- **245** (S1452, lambda): "the trace does not confirm whether the `Deforesting` trait ...
  would accept the concrete type ... relies on information outside the trace." This also matches
  its "Changes if" condition, and here the resulting label (Insufficient context) **does** match
  `error_bucket = vague_docs`'s mapped label -- so 245 fully resolves to agreement.

Net effect if both are accepted: the rubric's hallucination count among the 24 misclassifications
drops from 15 to 13 (bucket's count is 11); 245 stops disagreeing with its bucket entirely, 48's
disagreement narrows but doesn't close.

This is one independent model call per instance, not a vote or a tie-break procedure the team
pre-registered -- treat it as a second opinion to weigh, not an automatic override of
`misclassification_scores.csv`. That file is Sachi's; I haven't edited it.

## 2. Base-rate sample (review_flagger.py on 25 unverified warnings)

`review_flagger.py` is `FINAL_RECOMMENDATION.md`'s "flag for human review" idea as a real,
runnable script: for any FP-verdict warning, run blind re-derivation v2; disagreement -> flag for
review, agreement -> pass through. It needs no ground truth, which is what makes it usable
outside the curated 33+24.

Sample: 25 FP-verdict instances drawn (seed 42) from the 274 eligible candidates in the
evaluation pool that are outside both the 33-warning subset and the 24 misclassifications --
i.e., warnings nobody on the team has manually checked. IDs in `base_rate_sample_ids.csv`, raw
results in `review_flagger_results.csv`.

**Result: 15/25 (60%) flagged.**

Important caveat: there is no `true_label` for this sample, so "flagged" means "blind
re-derivation disagreed with the original FP verdict", not "was wrong". This number isn't
directly comparable to the 8/22 (36.4%) regression rate measured on the curated control set --
that figure is against known-correct verdicts; this one isn't against anything.

The honest read is that this sample is simply uninformative about the mechanism's real-world
precision one way or the other: a 60% disagreement rate is consistent with the mechanism
over-flagging, but equally consistent with the uncurated pool just containing more genuine
issues than the hand-picked control set does (267/291 sound warnings were chosen to be clean
examples, not a random slice). Resolving which it is would need a few of these 25 manually
checked against `true_label`, which is out of scope here. Worth noting as an open question
for the final writeup, not a conclusion either way.

### 2a. Manual check of 8 flagged instances (follow-up)

To get past "uninformative," I manually read 8 of the 15 flagged instances myself -- the real
rule doc and the real Java the agent read (both already in `review_flagger_results.csv`'s
trace, no external fetch needed), not just comparing two model opinions. This is one
annotator's read, done the same way the team scored the 24 misclassifications, not a second
official ground-truth label.

**47 (S5669, OpenTripPlanner)** -- `createAffectsLine(lineRef.getId(), null)` passes bare
`null` to a `String... stopIds` vararg. The method's own `if (stopIds != null)` check means it
behaves safely, but that's not what the rule is actually about -- its noncompliant example is
exactly "bare `null` to a vararg", and its compliant fix is an explicit `(Object) null` cast,
which this code doesn't have. **Agrees with the flag (TP)** -- the original's "unambiguous"
claim undersells what the rule's own doc flags.

**114 (S4423, openstack4j)** -- `UntrustedSSL` class, `SSLContext.getInstance("TLS")`. Original
FP reasoning says fixing the protocol string would "break" the class's intended untrusted-SSL
behavior. But the class's actual untrusted behavior comes from its `TrustManager` (accepts all
certs) and `HostnameVerifier` (accepts all hosts) -- both read in the same trace -- which are
independent of the protocol-version string. Swapping `"TLS"` for `"TLSv1.2"` doesn't touch
either. **Agrees with the flag (TP)** -- the original conflates two unrelated security knobs.

**134 (S1221, dataenum)** -- `public static boolean equal(@Nullable Object a, @Nullable Object
b)`. Two-arg, static -- syntactically nothing like instance `Object.equals(Object)`, and a
well-known idiom (same shape as Guava's `Objects.equal`). **Disagrees with the flag** -- I think
the original FP call is right; the blind re-derivation's TP is too literal about the name
without weighing the disambiguating static two-arg signature.

**493 (S127, epubcheck)** -- `for (int i = 0; ...; i++) { ... case "out": fileOut = new
File(args[++i]); ... }`. Classic manual CLI-arg-parser index-skip, not the rule's
decrement-the-counter noncompliant example. **Disagrees with the flag** -- a defensible,
idiomatic pattern; "fixing" would be a style preference costing a parser rewrite for no
functional gain.

**601 (S1172, jts)** -- `void menuSaveAsXml_actionPerformed(ActionEvent e)`, `e` genuinely
unused, only one caller (`tbFrame.menuSaveAsXml_actionPerformed(e)` from inside the *real*
`actionPerformed` override). Original's Q1 invokes the doc's "overrides and implementation
methods" exception -- but this method doesn't override anything; it's a plain helper that
merely shares a naming convention with the real override next to it. **Agrees with the flag
(TP)** -- this looks like a real misreading of the doc fetched in the same trace.

**640 (S125, jts)** -- the flagged line has an explanatory comment directly above it ("MD -
don't use this heuristic - it's too restricting"). **Disagrees with the flag** -- the
original's "kept deliberately, with a reason" read matches what's actually there.

**920 (S135, Nukkit)** -- the flagged loop has two `continue`s whose bodies are identical
(`changed = true; continue;` in both branches), so they merge into one `if (condA || condB)`
with no clarity loss. Original claims fixing "would complicate the code," which doesn't hold up
given how mechanical the merge is. **Agrees with the flag (TP)**.

**927 (S106, jbehave-junit-runner)** -- `System.out.println` inside a test-only verification
helper; the agent's own search for `logger` across the entire project (test and main) found
nothing. **Disagrees with the flag** -- no logging infra exists to switch to, and this is
debug output in test code, not production logging.

**Split: 4/8 agree with the flag (real catches), 4/8 disagree (false alarms from blind
re-derivation itself).** That ~50% false-alarm rate among flags matches the "over-eager-TP
bias" `dry_run_findings.md` already documented for this same mechanism on the curated set.
Applying that split to all 15 flagged (rough, from 8 samples): roughly 7-8 of the 25 would be
genuine catches and 7-8 false alarms -- putting the false-alarm rate at roughly 30% of the
sample, close to (and not clearly worse than) the 36.4% control-set regression rate. The 60%
headline number was overstating the practical cost; about half of what it flags looks like it's
flagging something real.

Caveat: 8 of 15, one annotator, not checked against any official `true_label`. Worth a second
pass (more instances, maybe a second rater) before leaning on the extrapolated ~30% number.
