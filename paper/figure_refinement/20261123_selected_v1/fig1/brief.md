# Confirmed content brief for Fig1

The user approved producing three layout candidates from the preceding plan. This is a JOSS-oriented overview of implemented software and companion evidence handling, not a new detector architecture.

Task preparation freezes requests, model settings and actual provider outputs before a repeatable Dataset supplies text, labels and source identities. The core connects Dataset, Attack, Detector and Metrics. Attack touches only AI-labelled text, computes each transformation once, and shares byte-identical variants across detectors; human controls bypass the Attack. Clean AI originals are retained too. Detector may use the explicitly named full-text adaptation, with native-tokenizer chunk spans and character-weighted aggregation. Core Metrics uses strict threshold decisions and existing statistical functions.

Companion instrumentation incrementally records text identities, actual variants, chunks, scores and completion/failure status. Hash-checked offline replay and study analysis read those artifacts without rerunning generators, rewriters or detectors. Development-frozen thresholds and separately joined rewrite-quality records enter this companion analysis. A valid quality-record join does not certify fidelity, and quality is not an outcome-dependent exclusion filter. The companion calibrated analysis excludes the neutral sentinel separately; the core strict comparison alone is not presented as that calibrated rule.

All modules are existing project implementation or reused functionality. No novelty ranking against other platforms is implied. Four replaceable core interfaces, preparation, evidence recording and offline study analysis have intentionally distinct boundaries.

Sources: docs/architecture.md; humanizer_bench/runner.py; humanizer_bench/generation.py; humanizer_bench/detectors/fulltext.py; scripts/run_experiment.py; paper/zenodo/v2_review/manuscript.md §§3.1–3.4.

Caption draft: humanizer-bench separates frozen preparation, interchangeable evaluation interfaces, and companion evidence handling. AI variants are computed once and shared while human references remain unchanged. Incrementally saved text and chunk/score records support hash-checked replay and frozen-threshold analysis without new model inference; quality records remain separate evidence rather than a fidelity certificate or automatic filter.


## Candidate layout

Horizontal pipeline. The four interfaces form the main reading path; a companion archive/replay band underneath makes evidence reuse visible. Prepared inputs feed Dataset; study settings reach only offline study analysis.

## Selected refinement

User selected A and requested consistent group colors, essential labels only, and richer semantic graphics. Original SVG icons now show frozen documents, human/AI inputs, shared variants, four illustrative detector backends, metric summaries, an evidence store and offline replay. Diagram qualifications are in captions.md. The selected topology and core/companion boundary remain unchanged.
