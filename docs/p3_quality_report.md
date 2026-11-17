# P3 score-blind attack quality checkpoint

The implementation is ready, but the complete P3 matrix has **not** started. The
development-only pilot does not qualify the current MT/synonym pair as effective,
meaning-preserving readable attacks. The maintainer is being consulted about the
attack route before detector outcomes are examined. The separately agreed small
RAID validation follows P3 and does not replace the frozen P1 population.

## Evidence and sampling

- Pilot summary: `results/hf-matched_none_quality-pilot_20261117-2333.json`.
- Complete inputs and outputs: the same-stem `.rewrites.jsonl`, SHA256
  `4c9e5184c03a308e24ca29d7e4340fe26759a8688c186b3a484a99cbc9ba08e4`.
- Root review: `results/hf-matched_none_quality-review_20261117-2340.json`.
- Independent review: `results/hf-matched_none_quality-pilot_20261117-2333.independent-review.json`,
  including all 64 MT/synonym judgments, input/output hashes and reconciled counts.

The pilot selected 32 AI texts from the disjoint P2 development population: eight
from each sorted word-length quartile, seed 29. It ran four attacks, saved all 128
outputs and their diagnostics, and scored no detectors. Pilot execution took
19.12376524999854 seconds. The complete configuration, corpus identity, model
revisions and library versions are in the summary. No rows were discarded after
inspection.

| Attack | Texts changed / attempted |
|---|---:|
| Sentence merge | 23/32 |
| Character noise | 32/32 |
| English/French/English MarianMT | 32/32 |
| Conservative WordNet substitution, rate 0.1 | 0/32 |

## Back-translation: normal termination does not imply fidelity

Root inspected every original/output pair for propositions, entities, numbers,
negation and readability relative to the input. Root's labels are:

| Dimension | Count |
|---|---:|
| Meaning preserved | 16/32 |
| Meaning changed | 12/32 |
| Meaning uncertain | 4/32 |
| Readable | 20/32 |
| Awkward | 12/32 |
| Broken overall | 0/32 |
| Both preserved and readable | 13/32 |

The independent agent also inspected all outputs, without detector outcomes. It
agreed on the main failures but differed on two borderline meaning labels: root
called the deleted action in “holding hands” changed, and the lonely/alone
distinction uncertain; the independent review assigned uncertain and changed,
respectively. These are AI-assisted judgments, not human annotation or a validated
estimate of semantic-error prevalence. The per-row records preserve this ambiguity.

Unambiguous examples from the archive include:

| Development row | Input → output | Consequence |
|---|---|---|
| 95 | Sweatshops → Sugar shops | Changes the subject of the definition. |
| 343 | Times Now → Time's up | Corrupts a named news channel. |
| 713 | most beautiful → more beautiful | Destroys the superlative/comparative distinction being explained. |
| 781 | butterfly versus moth → butterfly versus butterfly | Destroys the central comparison. |

All 182 sentence/translation-leg operations terminated without input truncation,
output-cap hits, blank output or forced-EOS-at-cap flags. Maximum input and generated
lengths were 88 and 90 tokens. These technical safeguards worked; they did not catch
semantic corruption. Existing errors in the original Alpaca responses were assessed
separately and were not counted as translation-created errors. The sample did not
test preservation of executable code.

## Synonym substitution: coverage and sampling explain the no-op

The conservative rule requires source and target to be exact lowercase single-word
lemmas, each having exactly one WordNet synset across parts of speech, shared by
both words. It avoids guessing sense or morphology. Only 24 positions in 15 of the
32 texts qualified, among 1,308 whitespace-delimited words (1.83%). Applying the
fixed 0.1 replacement probability selected none.

Under independent Bernoulli selection the probability of selecting none of these
24 positions is `0.9**24 = 0.07976644307687256`. This calculation explains why the
observed no-op is plausible; it is not a second experiment. Meaning preservation
by identity is not evidence of a useful attack, and quality among changed outputs
cannot be estimated when there are no changed outputs. A future null detector drop
under this configuration could reflect low attack coverage rather than robustness.

## Decision pending

The current pilot is preserved as an unsuccessful qualification attempt. It is not
a software verification failure, and no tolerance or detector threshold is being
changed. The pending research choice is whether to improve both readable attacks,
retain the classic implementations with substantially narrower audit claims, or
improve synonym coverage while keeping MarianMT as an explicitly flawed control.
Any change is recorded before full detector scoring, without selecting settings on
their detection effects. Noise remains a destructive sensitivity control.

The code baseline at the beginning of this work was `174 passed in 21.93s`; after
P3 implementation the complete suite measured `213 passed in 21.40s`. The runner
archives complete rewrites and individual scores and can reuse a complete,
hash-verified rewrite archive if scoring later fails. No experiment has been
described as a completed P3 matrix.
