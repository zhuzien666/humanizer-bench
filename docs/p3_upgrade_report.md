# P3 attack-quality upgrade: measured development evidence

The maintainer selected upgrading attack quality before full P3. The original
P1 corpus and P2 detector cutoff remain frozen. No attacked-text detector
performance has been evaluated. The 64-row attack-confirmation selection remains
unopened; all results here concern the original 32 development exploration texts.

## Sources

The following stems identify complete summaries, `.rewrites.jsonl` archives and
same-stem `.independent-review.json` files under `results/`:

- `hf-matched_none_quality-pilot-synonym-rate1_20261118-0158`
- `hf-matched_none_quality-pilot-classic-beam4_20261118-0159`
- `hf-matched_none_quality-pilot-big-beam4_20261118-0202`
- `hf-matched_none_quality-pilot-contextual-synonym_20261118-0229`

`results/hf-matched_none_quality-split_20261118-0156.json` freezes the original
32 exploration IDs and 64 disjoint confirmation IDs. The original protocol hash
still verifies; subsequent exploratory amendments are separate files.
`results/hf-matched_none_upgrade-source-validation_20261118-0229.json` verifies
the first three runs' code/config/archive identities against source checkpoint
`837db46`, without inference. Contextual inference uses committed `daddec6`.

## Completed exploration

| Configuration | Text changed | Effective lexical change | Meaning preserved among changed | Preserved and no readability degradation among changed | Severe new errors |
|---|---:|---:|---:|---:|---:|
| Original monosemous WordNet, rate 1 | 15/32 | 13/32 excluding spelling-only outputs | 11/15 | 8/15 | 1 |
| Original Marian, four beams | 32/32 | 31/32 | 14/32 | 13/32 | 11 |
| Larger Marian, four beams | 30/32 | 26/32 | 18/30 | 17/30 | 6 |
| POS/monosemous WordNet/context model, first settings | 1/32 | 1/32 | 1/1 | 1/1 | 0 |
| POS/expanded WordNet/context model, second settings | 27/32 | 27/32 | 12/27 | 10/27 | 7 |

These are AI-assisted qualitative judgments, not human annotations, population
fidelity estimates or machine-text detection metrics. Identity cases are excluded
from changed-output quality. The big-MT reviewer received several root-identified
candidate problems before completing its labels; its record discloses this
limitation, and it is not presented as a fully blinded review. Root also read all
outputs and agrees that the concrete failures prevent qualification. Exact
per-row judgments and borderline cases are preserved rather than forced into
agreement. The fixed screens are in `docs/p3_attack_upgrade_protocol.md`.

## Why each first attempt is insufficient

Increasing the original synonym probability revealed problems hidden by the first
pilot's no-op: `ways` became `slipway`, `saying` became `locution`, and `a nutritious`
became `a alimental`. Dictionary monosemy of an exact surface form does not resolve
its grammatical role or context. The 24 replacements included three spelling
variants; there were 21 non-spelling replacement positions among 1,308 source
words. Higher coverage did not satisfy the changed-output fidelity screen.

The original MT model's four-beam search introduced unrelated European Union
report text while translating standalone numbered-list fragments. It also
changed `tearful` into `tear gas` and retained the original channel, superlative
and moth failures. More search is not a monotonic fidelity improvement.

The larger pair uses the fixed English/French Marian checkpoints recorded in
`references/mt-upgrade/manifest.json`, explicit CPU float32, four beams and a
512-token strict limit. It improves many passages and retains `Times Now`, but
still changes the comparative/superlative distinction and attributes a moth
feature to butterflies. Its all-output meaning count is 20 preserved, 11 changed,
1 uncertain; no-readability-degradation is 27/32. These fall below the fixed
screen of at least 29 meaning-preserved and 31 non-degraded, with zero severe
errors, at this sample size. The pilot took 144.6898719589808 seconds. Quality,+rather than compute alone, prevents promotion to the confirmation study.

Both MT arms completed all 182 translation legs without truncation, output-cap,
blank or missing-EOS flags. Passing these technical checks does not establish
fidelity. The complete original and translated sentences remain in the archive.

The first contextual lexical candidate avoids the observed bad substitutions,
but edits only `website` to `site` in one printer-software sentence: 1/32 texts
and 1/1,308 word positions. Its source-POS monosemy filter rejects 337 positions.
Only 24 positions reach the independent masked language model; 23 then fail the
probability screen. Raising the document edit budget cannot help this sample,
because no qualified position was rejected by that budget.

## Current next steps and scope

The next contextual candidate is specified before inference in
`docs/p3_contextual_synonym_v2_protocol.md`. It admits matching-POS WordNet senses
and uses a new, explicit exploration probability configuration. Its run is now
archived as `hf-matched_none_quality-pilot-contextual-synonym-v2_20261118-0236`:
27/32 changed texts and 66/1,308 source-word substitutions. Coverage improves,
but newly fluent phrases change core meaning: book reviews -> record reviews,
the product of masses -> intersection of masses, sugar -> bread, and love ->
honey. This candidate is not qualified either. Its independent per-row review
is saved alongside the run: 12/27 changed outputs preserve meaning and only
10/27 also avoid readability degradation, with seven severe errors. Of 66 edits,
two are spelling variants; non-spelling replacement coverage is 64/1,308.
The review verifies the frozen POS/probability/offset/sense-support conditions
and deterministic edit budget. This is a measured failure of the candidate
method despite following its rules; the confirmation group is not accessed.

The separate archive-only threshold sensitivity analysis is
`results/hf-matched_none_contextual-synonym-coverage-sensitivity_20261118-0235.json`.
It exactly reconstructs the first contextual outputs and then saves 576 derived
rows for 18 probability configurations, without new model inference. Within that
old monosemous candidate pool, even loss 8/floor -10 changes only 11/32 texts;
changing probability cutoffs alone does not resolve sense/coverage tradeoffs.

The bounded MT exploration and both contextual lexical attempts did not produce
a qualified readable attack. The maintainer is being consulted about a dedicated
local paraphrase-model trial versus retaining upgraded MT as a quality-limited
control. The latter route must also acknowledge that a qualified lexical attack
has not yet been established; it cannot assume that gap has been filled.
No failed trial is silently replaced or called meaning-preserving. The final P3
matrix, gate JSON and RAID study remain unrun.

Software validation after the first contextual implementation measured
`241 passed in 24.78s`; after the second variant it measured
`245 passed in 24.52s`.
README, teaching CLI and registry remain untouched. All work and inference stay
local; necessary pinned resources were downloaded with source/license/hash records.

The root decision and all five source/review hashes are aggregated in
`results/hf-matched_none_upgrade-decision_20261118-0242.json`. No variant is
qualified and Gate P3 is explicitly `not_run`. `docs/p3_analysis_review.md` records
the separate frozen-config/shape/quality-authority checks still required before
and after the future main matrix; generic analyzer `completed` is insufficient.
