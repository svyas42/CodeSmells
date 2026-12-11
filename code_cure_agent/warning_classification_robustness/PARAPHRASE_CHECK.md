# Paraphrase manual check (Experiment 2)

**Status: CHECKED (Richa Jha, 2026-11-10).** Variants in `paraphrase_variants.json` were drafted by an LLM
(Claude) and manually reviewed against the criteria below before the live run.
Tick each box only if the paraphrase keeps the exact TP/FP decision criterion of the original.

## Decision criteria each question must preserve

| Q | Criterion that must survive paraphrasing |
|---|---|
| Q1 | Asks whether the violation is *correctly raised* AND whether the rule's underlying problem *applies here* (two parts). |
| Q2 | Asks *intentional* (functionality/design reasons conflicting with the rule) vs. *unintentional* (oversight, laziness, style misprioritization, error). Keeps the parenthetical examples. |
| Q3 | Asks whether it's fixable *without breaking important functionality*; scope allows multi-line / other-file / caller changes; applies *even if Q2 said intentional*; states fixing *should be preferred* if any way exists. |

## Checklist

| Item | v1_lexical | v2_restructure |
|---|---|---|
| Q1 keeps both parts (raised correctly + problem applies) | [x] | [x] |
| Q2 keeps intentional vs. oversight dichotomy + all example reasons | [x] | [x] |
| Q3 keeps "without breaking important functionality" strength (not stronger/weaker) | [x] | [x] |
| Q3 keeps multi-file / callers scope | [x] | [x] |
| Q3 keeps "even if intentional in Q2" clause | [x] | [x] |
| Q3 keeps "fixing should be preferred" bias | [x] | [x] |
| No new information, hints, or examples added | [x] | [x] |

## Review decisions

- v1 Q3: "significant functionality" reverted to **"important functionality"**: "significant" could read as a
  higher bar, nudging the agent toward TP.
- v2 Q3: "there may still be a way to fix the violation; is there?" replaced with the neutral
  **"could the violation perhaps still be fixed?"**: the original draft asserted a fix may exist, a possible hint toward TP.
- All other wording accepted as drafted.

## Wording choices flagged during drafting

- **v1 Q3, "significant functionality"** (original: "important"). Chosen as a near-synonym;
  if it reads as a higher bar than "important" to you, change it back to "important".
- **v1 Q2, "carelessness"** (original: "laziness"). Slightly softer; still an
  unintentional-cause word.
- **v1 Q1, "properly reported"** (original: "correctly raised"). Same meaning in SonarQube terms.
- **v2 Q3** splits the "is there maybe still a way" question into a statement + "is there?".
  Check it still reads as a question the agent must weigh, not a hint that a fix exists.

Reviewer: Richa Jha  Date: 2026-11-10
