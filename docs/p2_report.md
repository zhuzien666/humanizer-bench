# P2 numerical validation and diagnosis

## Resumed diagnosis

The maintainer resumed work and authorized a tolerance policy tied to the research
objective. The original failed record below is unchanged. The revised method separates
same-precision formula equivalence from cross-precision sensitivity; see
`docs/p2_numerical_policy.md`.

Measured diagnosis:
`results/hf-matched_fast_detect_gpt_precision-diagnosis_20261117-2151.json`.
Revised 15-case author conformance:
`results/hf-matched_fast_detect_gpt_author-validation_20261117-2152.json`.

All 15 repeated forwards produce bitwise-identical logits. Comparing the local and
pinned author formulas on the same logits, both in float64, gives a maximum absolute
difference of `4.090061622719077e-12`; all pass the fixed
`1e-10 + 1e-10 * abs(reference)` bound. The largest author32-versus-production64
difference across these probes is `0.000228516861122241`. No pairwise rank reversal
or decision change at the fixed raw cutoffs -2, -1, 0, 1 and 2 occurs in the probes.

The first passage exactly reproduces both values in the old failure using a single
captured forward. Its score difference decomposes into:

| Contribution to author32 minus production64 | Measured value |
|---|---:|
| Numerator computation | +0.00018909224891849516 |
| Variance/denominator computation | -0.000020735536278217536 |
| Remaining arithmetic rounding | +0.00000004508006743986464 |
| Total | +0.0001684017927077175 |

Source: the diagnosis result, `cases[0].error_decomposition`. The numerator is observed
log likelihood minus conditional mean. In float32 those quantities are
`-122.35784149169922` and `-104.95027160644531`, compared with float64 values
`-122.35855731028241` and `-104.94851906215217`. Their accumulated errors dominate the
score difference. Float32 probability-mass sums depart from one by up to
`6.720340226307187e-05` on this passage, versus about `9.55e-15` in float64.

This localizes the reproduced discrepancy to finite-precision statistic computation.
There is no observed forward nondeterminism, token misalignment or formula disagreement
in these checks. Historical forward equality cannot be proved retroactively because
the old run did not archive logits; the new run nevertheless reproduces the entire old
gap on one tensor. Original-case tensors are now saved losslessly in the diagnosis NPZ.

The production float64 statistic is unchanged. Revised conformance has passed, and the
frozen P2 protocol now also saves same-forward author32 diagnostics for development and
test data. Actual metric, decision and Gate sensitivity must be measured on that full
experiment before claiming practical equivalence; the 15 probes alone are insufficient.

## Original checkpoint outcome

The initial P2 attempt stopped at its implementation-validation checkpoint under the maintainer's rule
that validation failures stop further work. Development preparation, development
scoring, threshold calibration, held-out performance evaluation and P3 were not run.
No tolerance, model, statistic, score direction or threshold was changed after failure.

Numerical authority:
`results/hf-matched_fast_detect_gpt_author-validation_20261117-2120.json`.
That file records the exact source hashes, checkpoint, software versions, token IDs,
intermediate moments, scores, exception, timestamps and wall time.

## What was checked

The original [paper, version 3](https://arxiv.org/abs/2310.05130v3), and two immutable
author-code snapshots are archived under `references/fast_detect_gpt/`, with URLs,
licenses and SHA256 hashes. The paper-era analytical function at commit
`ad79b4737da4cded191de37b960e154317c7f2f9` and the current function at
`971b05202bac2bb504d60c0ac0812fea7a8f7c82` have identical abstract syntax trees.
All archived reference-file hash checks passed.

The implementation is a small-model black-box analytical Fast-DetectGPT variant using
one pinned distilgpt2 surrogate for both sampling and scoring. It does not reproduce
the paper's larger-model settings. Model inference is float32; the local implementation
uses float64 centered moments for numerical stability. The original function operates
at the supplied logits' dtype.

The proposed performance protocol is preserved in `docs/p2_protocol.md` and
`scripts/configs/p2_protocol.json`: independent 400-pair development calibration,
unchanged P1 2,000-per-class test data, and matched-pair bootstrap acceptance checks.
Its author-validation fields remain unset, so the orchestrator refuses experimental
inference. The orchestrator implementation has not been run on real development or
test data.

## Observed numerical discrepancy

The fixed float64 toy logits match both pinned author functions with absolute
difference `1.3322676295501878e-15`, below the fixed `1e-10` toy tolerance.

On the first independent English sanity passage, token alignment passed and 25
next-token positions were scored:

| Quantity | Measured value |
|---|---:|
| Local float64-moment discrepancy | -1.333719331815901 |
| Author function on float32 logits | -1.3335509300231934 |
| Absolute difference | 0.0001684017927077175 |
| Fixed real-logit tolerance | 0.0001 |

Source: `results/hf-matched_fast_detect_gpt_author-validation_20261117-2120.json`,
`text_checks[0]`. The validator stopped immediately; the remaining sanity passages
and the second real-text author-function comparison were not completed.

The fixed criterion therefore failed. Different arithmetic precision is a plausible
explanation because the float64 toy comparison agrees, but this has not been isolated
by further diagnostics. The present evidence establishes a numerical conformance gap.
It does not establish a held-out detection failure, a failed paper reproduction, or
that the local higher-precision statistic is mathematically incorrect.

A later resumed diagnosis should compare precisions on identical logits and preserve
this result and the original rule. It must precede any new experimental scores.
