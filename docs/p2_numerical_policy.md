# P2 numerical diagnosis and revised validation policy

This policy is set before the new numerical diagnosis and before any development/test
scores. The maintainer resumed work after the original conformance failure and allowed
the tolerance policy to reflect the project's actual objective. The original failed
record remains unchanged:
`results/hf-matched_fast_detect_gpt_author-validation_20261117-2120.json`.

## Separate formula correctness from arithmetic precision

The original real-text check compared a local float64 statistic from one forward pass
with the author's float32 statistic from a second forward pass. Its `1e-4` tolerance
therefore conflated formula equivalence, statistical arithmetic and repeated inference.
It remains a valid record of that failed check; it does not by itself identify the cause.

For the new formula check, capture the actual model logits used by `score()` once.
Use those exact shifted tensors and labels for the local statistic and each pinned
author function. Cast the existing float32 logits to float64 for both calculations;
do not rerun the language model in float64. Require:

```
abs(local64 - author64) <= 1e-10 + 1e-10 * abs(author64)
```

Retain source hash checks, token alignment, independent small-vocabulary enumeration
and explicit missing-signal handling. No model, production statistic, score direction
or learned threshold changes to obtain numerical agreement.

## Diagnose the original gap

Use the three pre-existing independent sanity passages and their predetermined
repetitions of 1, 2, 4, 8 and 16 copies. These texts do not select a detector threshold.
Capture one forward per case; separately repeat that exact model input to measure
bitwise logit equality and maximum absolute difference.

On the captured logits, record local64, author64, author32 and centered32 results,
their observed log likelihood, conditional mean/variance, numerator and probability
normalization errors. Decompose the author32/64 statistic gap into numerator and
variance contributions. Preserve the input IDs and logits losslessly for later
analysis without inference. Report cross-precision errors and fixed-cutoff decision
differences. They are sensitivity measurements, not the formula-equivalence criterion.

## Measure consequences in the actual P2 experiment

The production statistic remains float64. Enable optional diagnostics that compute
the author32 statistic from the same already-produced logits, after the production
calculation. Store it alongside every development and test row. This adds arithmetic,
not another model forward. A nonfinite author32 reference is explicitly flagged and
does not silently change the production score or abstention status.

Production calibration fits `c64` once using development64 only. The primary test
evaluation uses production64 at that fixed cutoff, with the original acceptance gate.
For sensitivity, also compare author32 at the same `c64`, and author32 at a separate
`c32` fitted using development32 only with the identical calibration rule. Neither
comparison changes the production cutoff.

Use shared matched-pair bootstrap draws to compare the same examples. Retain exact
prediction-flip IDs, API-score AUC, accuracy, FPR, abstention and judged raw-statistic
AUC. An invalid author32 result is not relabeled as genuine missing evidence to obtain
a complete comparison.

Flag the precision comparison for reassessment if any absolute AUC/accuracy/FPR
difference or prediction-disagreement fraction reaches `0.001`, or if the Gate P2
verdict changes. This is a project reporting scale of 0.1 percentage point, not a
universal floating-point tolerance. All differences below that scale are still saved.
It is materially smaller than the already measured P0 attack effects, and the
original accuracy/AUC acceptance gate remains unchanged.

The sanity diagnosis locates numerical mechanisms; the full held-out comparison
measures their practical effect. Neither result alone substitutes for the other.
