# Current-version audit of the JFLEG tie-break convention

The current measurement supports the convention mechanism, with different exact
rates from the sprint's historical summary. On the first 300 learner sentences,
298 neutral scores become false accusations under `>= 0.5`. Strict `> 0.5`
produces zero accusations, while the detector still abstains on 298/300 inputs.
Neither presentation establishes useful detection performance.

## Source and protocol

`results/jfleg_heuristic_tiebreak-audit_20261117-2343.json` records the API
configuration, actual sample sizes, source hashes, versions, UTC time, local
commit and duration. Its same-stem `.scores.jsonl` contains all 900 scored rows,
including full text, source, labels, scores, both decision rules, neutral flags
and the matched-pair identities where available. These are two overlapping
cohorts, not 900 distinct independent sentences.

The audit uses the current `HeuristicDetector`, without parameter changes, and
`NonNativeDataset(split="test", limit=300, with_control=False)`. An additional
`limit=600, with_control=True` cohort repeats the existing C2 sampling design;
pairing uses adjacency and `:corrections` tags. The cache was used in explicit
offline mode; the observed dataset revision was
`8b9fb0e6b3456ed57c9ba5524ef9e26b01177750`. Exact emitted examples are frozen in
the archive. No model or corpus was downloaded for this audit. Execution took
2.155037832999369 seconds.

## Measured rates

| Cohort/view | n | FPR `>` | Accuracy `>` | FPR `>=` | Accuracy `>=` | Abstention, both rules |
|---|---:|---:|---:|---:|---:|---:|
| First learner sentences | 300 | 0/300 = 0% | 100% | 298/300 = 99.33% | 0.67% | 298/300 = 99.33% |
| All emitted learners/corrections | 600 | 0/600 = 0% | 100% | 597/600 = 99.50% | 0.50% | 597/600 = 99.50% |
| Matched learner view | 294 | 0/294 = 0% | 100% | 292/294 = 99.32% | 0.68% | 292/294 = 99.32% |
| Matched correction view | 294 | 0/294 = 0% | 100% | 293/294 = 99.66% | 0.34% | 293/294 = 99.66% |

All labels are human, so accuracy here is simply one minus FPR; it does not
measure ability to identify machine text. Every individual change of prediction
equals the indicator `score == 0.5`. The first-300 FPR difference is 0.9933333333,
with row-paired bootstrap 95% interval [0.9833333333, 1.0], 4,000 draws, seed 0.
These are descriptive results for ordered sentence samples, not evidence of
fairness across writer populations.

The raw audit's interval for the mixed 600-row view resamples individual rows;
it does not retain learner/correction source blocks. Do not use that interval
as the primary mixed-cohort uncertainty estimate. An archive-only independent
validation in `results/jfleg_heuristic_tiebreak-audit-validation_20261117-2343.json`
supplies a source-block interval while preserving the initial audit. Resampling
294 complete learner/correction pairs and 12 singletons gives a primary 600-row
difference interval [0.9883527454242929, 1.0]. It is numerically close to the
original row interval; correct clustering does not imply a wider interval in
every dataset. All score/text hashes, corpus identities, point counts and the
original row intervals independently reconciled from the archive.
The first-300 result is the primary illustration of the convention mechanism.

## What can enter the paper

The existing `examples/nonnative_fpr.md` explains the old heuristic example's
inclusive-rule problem, but does not archive the exact 99.3%-abstention and
1.000/0.003 rate combination in the sprint/decision summary. This current-version
audit does not reconstruct that missing historical experiment and does not
claim the old source environment was reproduced. The paper should use the
traceable current 298/300 versus 0/300 comparison, not combine rates from old
summaries into an apparent single result.

C3 is an accounting finding: an arbitrary treatment of an explicit no-evidence
state can dominate a rate. It does not establish that every tie at an arbitrary
probabilistic classifier's cutoff means abstention, and it does not demonstrate
machine-text sensitivity, document-level performance or demographic fairness.
The C2 perplexity findings remain separate results with their original scope.
