# Second-round candidate design

All candidates are separate files. The reviewed manuscript, raw scores, text,
registered thresholds, uncertainty intervals, and earlier figure rounds remain frozen.
Final numbering is deferred until the user chooses the layouts.

| Old ID | Placement | A | B | Evidence retained |
|---|---|---|---|---|
| 1 | Main | Detector-faceted vertical intervals | Working-point-faceted horizontal intervals | 4 detectors × 3 working points × 3 splits; Wilson 95% |
| 3 | Main | Task-faceted grouped interval points | Task × condition horizontal forests | 4 detectors × 3 conditions × 2 tasks; archived bootstrap 95% |
| 4 | Appendix candidate | Empirical score CDFs | Box + exact-score stacked dots | All clean human / AI scores; 2 detectors × 2 generators; threshold 0.5 |
| 5 | Appendix candidate | Two detector-faceted horizontal forests | Two stacked detector panels, categorical vertical intervals | Shared-human FPR and all six AI recalls per detector, first and full text; Wilson 95% |
| 6 | Main | Lost / Recovered bars + pooled edit scatter | Complete transition counts + generator-faceted edit scatter | All eight transition cells and 240 per-item edit/score records |
| A1 | Appendix | Condition × metric forests | Condition × detector categorical point intervals | Two overlapping cohorts, both conditions, all detectors; recall and AUROC with their archived CIs |

The chosen old Fig2 C receives a compact-only revision. No point, interval,
scale, color or marker meaning changes. Generous marker-to-frame clearance stays.

Plotting rules: Arimo ≥8 pt, full 1.1 pt frames, inward four-sided ticks, no grid.
Notes and caveats are in captions, not microtext inside panels. All probability
and AUROC displays retain the full 0–1 range plus marker padding, except the
human-FPR-only panels, which share a 0–50% display range covering every archived
estimate and interval. Edit-intensity axes cover the full observed 0–46.5% range
with ticks to 50%. Neither axis truncates the lower bound. HC3 score
distributions use an explicitly labeled symlog axis because scores span orders
of magnitude. Categories are not joined as if they were continuous treatments.

Historical diagnostics use the portable archive and the checksum-verified inputs
that produced the reviewed-paper archive, not the changed loose image files.
All original observations are retained. No KDE, smoothing, model calls,
new significance claims, new confidence intervals, or independent-cohort claims.
