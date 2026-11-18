# RAID precision reassessment: retain the registered production calculation

The original automatic RAID Gate remains **failed**. Its `review_required=true`
flag correctly implements the unchanged 0.001 reporting policy. Neither the
failed Gate, raw experiment, analyzed result, registration, original validator,
cutoffs nor model/statistic implementation is edited to obtain acceptance.

## Evidence and scope

- Completed analysis: `results/raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json`.
- Original failed Gate: `results/raid_three-detectors_transfer-gate_20261118-091939-412437.json`.
- Independent archive-only diagnosis:
  `results/raid_three-detectors_precision-review_20261118-092704-427875.json`,
  SHA256 `f567d59bfbd2b5d49ff859843da8c0bab13d4fc3ddc7db4a57a10c4d42a05e2f`.
- Its 6,000-row pair-loss sidecar SHA256:
  `bd4a3dde38df0d47f48217718227cf2ef5c6bcbd4e8c2b843f543bfa59b21dba`.

The P2 numerical policy distinguishes same-precision formula conformance from
cross-precision sensitivity. Its 0.001 threshold flags a comparison for
**reassessment**; it is not a universal equality tolerance. The final RAID
protocol also requires explicit review of an unresolved numerical flag. The
maintainer authorized evidence-based tolerance judgments when the project
objective is unaffected, while genuine validation failures must stop.

Only the same unchanged human reviews row920 flips under both previously fixed
float32 diagnostic cutoffs, in all five conditions. It has 126 input tokens and
125 scored positions, so the boundary event is not scoring-window truncation.
The stored statistics are z64=-0.3237931816695355 and z32=-0.3233765661716461;
cutoffs remain c64=-0.3237347833091946 and c32=-0.3235195726156235. All diagnostic
references are complete, finite and have valid variance. Production core/source
hashes remain identical to the accepted main study. Scalar arithmetic
reconstruction supports finite-precision sensitivity near a decision boundary;
it is not a new full-logit formula-conformance experiment.

The absolute consequences are retained: pooled accuracy 0.858 to 0.857 and
FPR 0.258 to 0.260; reviews accuracy 0.826 to 0.824 and FPR 0.336 to 0.340. News
classification metrics do not change. The largest absolute operational AUROC
difference is 0.000052. Absolute cell intervals are not declared invariant.
This is one unique input, not five independent failures.

For the project's primary paired robustness estimand, the diagnostic supplies a
stronger check than a small aggregate difference: all 500 pairs × 3 detectors × 4
controls have exactly equal integer correctness-loss numerators under production
and both fixed float32 counterfactuals. All 12 primary contrast function arguments
(left/right half-integer loss vectors, pair-domain strata, seed, draws and
confidence) are identical. Their deterministic bootstrap distributions and
intervals are therefore identical without repeating 20,000 draws. An additional
actual rerun of 36 pooled/domain cell-drop bootstrap calls (1,000 draws, seed0)
finds maximum endpoint difference zero. This last finding is empirical, not an
assumption that separately divided floating-point accuracies always cancel.

## Recorded judgment and remaining validation

Retain **the already registered production64 calculation** and permit a separate,
explicit post-review acceptance path. This does not select a more favorable
precision, change a cutoff or relax 0.001. The trigger remains visible, together
with the absolute metric sensitivity. The primary paired conclusions are
unchanged at the complete per-pair input level, which is the reason to continue.

Acceptance is conditional on a new archive-only validator independently checking
the bound evidence and completing every original Gate check. It must reproduce
only the original precision-review failure using the unchanged validator, reject
other failures, independently reconstruct the narrow shared-human flip/invariance
case, and run all remaining identity, provenance, authorization, stratification,
cell, contrast, precision and archive checks. Its result must distinguish
`original_automated_gate_passed=false` from `post_review_acceptance`. A failed new
check stops acceptance; this document alone is not a passed validation.

This is a retrospective reassessment under the reporting policy. It is not the
original preregistered automatic Gate passing, an independent redraw of every
interval, or proof of precision invariance for absolute FPR, accuracy or AUROC.
