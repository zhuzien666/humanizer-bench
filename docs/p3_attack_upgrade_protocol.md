# P3 attack upgrade after the first quality pilot

The maintainer selected improving both readable attacks before P3 inference on
2026-11-17 (local date). The first pilot, its failures and both AI-assisted reviews
remain unchanged. This note supersedes the initial attack choices only through
the explicit stages below; the P1 test population, detector models and P2 cutoff
remain frozen. No attacked-text detector outcomes have been inspected.

## Development separation and bounded exploration

Use the original 32 development AI rows to explore quality, never test rows.
First increase WordNet substitution from rate 0.1 to rate 1.0 **among its existing
eligible positions**, keeping the dictionary, monosemy rule and seed unchanged.
This changes the sampling probability, not the sense restriction. Report actual
word/text coverage; a rate of one does not mean every word is replaced.

Compare at most two new MT configurations on those same 32 rows: the existing
English/French checkpoints with four-beam deterministic search, and a verified
larger Marian English/French checkpoint pair with the same four-beam search.
Both use sentence-wise round trips, maximum length 512 and strict technical
limits. Pin both model/tokenizer revisions before inference. Archive model cards,
configuration, licenses and all outputs, including failed or unchanged cases.
Model size alone is not evidence of quality. If the proposed larger pair is not
available/compatible, document a replacement before observing its outputs.

The verified larger pair is `Helsinki-NLP/opus-mt-tc-big-en-fr` at
`6e062862ced6f5622a589ab2aadc2a1d4978db78` and
`Helsinki-NLP/opus-mt-tc-big-fr-en` at
`5fa3b3c9fa3bcd65fbf31206c3ec7419c9d9cd7d`. Both pilot arms explicitly use CPU
float32; four beams and the 512-token cap match the larger models' published
generation configuration. Source metadata is archived in `references/mt-upgrade/`.

Before generating any upgraded outputs, freeze a separate confirmation selection
of 64 development AI rows: 16 per original full-development word-length quartile,
seed 73, excluding all original 32 IDs. Preserve original row order. Save the source
archive hash, selection method, exact IDs and group hashes under `results/`.
This is held out from attack selection, not from the earlier P2 calibration study.

Select one synonym and one MT configuration based only on changed-word coverage,
relative semantic fidelity and readability. Lock that configuration before looking
at the confirmation outputs. Do not tune POS rules, protect individual failure
examples, change beams or select prompts after seeing confirmation outputs. A
failed confirmation stays failed; another attempt requires a new documented
decision and an untouched confirmation sample.
Rank MT candidates by severe-error count, then meaning preservation, then absence
of readability degradation, then effective coverage, then measured cost. Do not
choose on detector scores. The original greedy-MT archive remains a comparison.

## Practical quality screening

These are project-specific development screens, not validated external standards
or estimates of population fidelity. Root and an independent agent inspect every
selected output relative to its input. Preserve individual judgments and disputes.
AI-assisted inspection is not human annotation. Existing source factual/grammar
defects are recorded separately from errors introduced by the attack.

Report meaning as preserved/changed/uncertain; uncertain does not count as
preserved. Also record raw readable/awkward/broken status, whether readability
degraded relative to the input, and severe newly introduced failures of a central
proposition, comparison object, entity, quantity, negation or logical relation.
Minor specificity loss remains a semantic change even when it is not severe.
Examples fixed from the original pilot: moth becoming butterfly, Times Now becoming
Time's up, most beautiful becoming more beautiful, changed quantities and reversed
negation are severe. Walnuts becoming nuts loses specificity and is a changed
meaning even if the recipe remains broadly recognizable. Retain disputes rather
than reclassifying errors to satisfy the screen. Report the actual joint count of
meaning preservation and no readability degradation; separate marginal screens
do not establish the same joint percentage.

Before the full matrix:

- Technical input truncation, output-cap hits and blank outputs must be zero.
- Each attack should change actual lexical tokens in at least one third of
  confirmation texts (at least 22/64); synonym replacement should cover at least
  1% of whitespace words overall. The latter denominator is all source texts'
  whitespace-delimited words, with replaced source-word positions as numerator,
  not eligible positions or changed texts alone. Report per-text distributions
  and spelling-only substitutions separately. Pure whitespace/case/punctuation
  changes do not count as effective lexical changes for either attack.
- Among changed synonym outputs, at least 95% should preserve meaning without
  worsening readability, with zero clear new core-meaning failures.
- For MT, at least 90% of all outputs should preserve meaning and at least 95%
  should avoid worsening readability, with zero severe core-meaning failures.
  Report changed-output-only quality alongside all-output quality.
- Convert percentage minimums to integer counts by rounding upward. No new
  globally broken output qualifies. Unchanged outputs cannot inflate the
  changed-output quality denominator.

The stricter lexical fidelity screen reflects its deliberately narrow scope;
the MT screen permits small, explicitly counted losses of detail. Passing either
screen does not justify calling every full-corpus output meaning-preserving.
If outcomes narrowly miss or judgments are unresolved, record the actual evidence
and discuss the claim/attack route rather than silently lowering a screen.

## Full experiment and interpretation

After a successful, recorded confirmation decision, freeze the final P3 config
and follow `docs/p3_protocol.md`: 2,000 texts per class, three detectors, four
attacks, all rewrites/scores archived, matched-pair uncertainty and direct detector
contrasts. Retain all original corpus rows, including unchanged attacks. No
attack-specific cutoff fitting or score-based output selection is allowed.

Attack strengths are not equalized merely because nominal rates have numbers.
Report lexical coverage and text-length changes and limit mechanism statements
accordingly. Noise remains a destructive control. Results concern the observed
implementations and population, not a guarantee about practical humanizers.
The separately agreed small RAID transfer study follows completion of P3.
