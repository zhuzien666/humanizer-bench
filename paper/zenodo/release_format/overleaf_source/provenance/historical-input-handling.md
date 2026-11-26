# Historical input handling and current validation

The manuscript reports the frozen scoring adapters and records indexed by E13.
An archive-only audit counted 78 of 7,547 held-out chunk scores at the historical
fallback value of 0.5 (Fast 40, HC3 19, RADAR 19, Desklib 0). Their recorded
weights were retained in document means. No held-out document score among 4,800,
or development document score among 240, equals that value. The frozen companion
analysis excluded an exact 0.5 from positive decisions. On these archived document
scores, this exclusion changes no decision relative to a strict threshold comparison.
These are implementation facts, not evidence for a calibrated uncertainty model.

The original numerical paths, classifications, weights, thresholds, raw archives,
and prior packages remain unchanged. Current `ValidatedDetector` and
`score_checked` calls raise `UnscorableInputError` for explicit missing-input
conditions and retain valid numerical midpoint scores. They were added after
the experiments. They were tested with technical fixtures and were not used to
rerun, filter, regenerate, or rescore the study. See the supplied input-validation
guide for the interface, full-document failure policy, and compatibility boundary.
