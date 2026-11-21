# humanizer-bench: Reproducible evaluation of human-AI text detection

Working software-paper draft, 2026-11-21. This is not a submission-ready JOSS
manuscript. Author metadata and bibliography formatting remain to be completed.
The task-matched demonstration and archive-only analysis are complete.
The text below describes implemented capabilities and measured use,
with remaining scope listed after the draft. The
earlier empirical audit in `paper/paper.md` is retained separately.

An expanded standalone preprint is prepared in `paper/zenodo/manuscript.md`
with a rendered PDF and candidate archival package. This shorter working draft
remains separate for a later journal-specific revision; author metadata is pending
by maintainer instruction, and no public deposit has occurred.

## Summary

humanizer-bench is a Python library for quantitative evaluation of human-AI
text detection. Researchers supply labelled human and machine text, select
detectors and text transformations, and compare predictions on shared inputs.
The library reports classification performance, false accusations of human
text, abstention and uncertainty in paired comparisons. Companion experiment
tools preserve configurations, original and transformed text, and individual
scores so that later questions can be investigated without repeating model
inference. Pretrained models provide detection and transformation components;
developing a new detector is outside the software's purpose.

## Statement of need

Researchers studying AI-text detection need to vary corpora, text-generating
models, detectors and rewriting conditions while keeping the other conditions
explicit. Independent scripts can introduce differences in text preparation,
thresholds, truncation or generated rewrites that obscure a comparison. An
aggregate accuracy value also leaves important questions unanswered: whether
human authors were falsely accused, whether a detector lacked usable evidence,
and whether a rewriting method changed the meaning of the text.

humanizer-bench supports researchers who need a small, inspectable evaluation
library and reusable evidence from their experiments. It separates evaluation
from the choice of detection method. Its core uses only Python's standard
library, while model-dependent components load optional dependencies when
needed. The intended workflow supports replacing one component at a time and
reassessing saved evidence after an experiment. It does not provide an
authorship verdict for individual students or treat detector scores as
calibrated probabilities of misconduct.

## State of the field

[MGTBench](https://github.com/xinleihe/MGTBench) provides reference detection
methods and benchmarks across datasets and generation sources.
[RAID](https://github.com/liamdugan/raid) supplies a shared detection benchmark
and evaluation code spanning generation and attack conditions.
[MGTEval](https://github.com/Liyuuuu111/MGT-Eval) describes an integrated
workflow for dataset generation, attacks, detector training and evaluation,
including uncertainty and robustness metrics. These projects establish that
interchangeable components and attack evaluation are existing capabilities,
not an unfilled category introduced by humanizer-bench.

The rationale for a separate library is an embeddable evaluation core with
explicit archival contracts. A fixed-source examination of MGTEval confirmed
substantial overlap: its evaluator accepts detector instances and attack datasets,
computes bootstrap intervals, and saves predictions and model information.
Its inspected prediction export includes a short text preview, with the original
text available through supplied datasets. We also executed its basic-metrics
helper on shared synthetic score fixtures. This was a component check, not a
full platform or inference comparison. The evidence and exact source version are
recorded in `results/joss_mgteval_common-workflow_20261120-060149.json`.

humanizer-bench concentrates on contracts that can be tested together: frozen
generation requests, shared transformations, explicit no-evidence decisions,
incremental failure evidence and reconstruction from complete text/chunk/score
archives. Maintaining those contracts in a small library supports integration
into research scripts. Modularity, conditional attack success, bootstrap and
saved predictions are established capabilities; none is claimed as unique.
The comparison does not establish that existing platforms could not be extended
to support the same workflow.

## Software design

The library separates repeatable datasets, text transformations, detectors
and statistical metrics. A dataset supplies labelled text with source
information. In the current laundering threat model, transformations apply
to machine-labelled examples while human controls remain unchanged. Within
an experiment, each transformation is performed once and its exact outputs
are reused by all detectors. This avoids both repeated generation cost and
differences caused by evaluating independently sampled rewrites.

Detector adapters expose a consistently oriented score, while their model
configuration and decision settings remain part of the experiment record.
The existing convention reserves a neutral score for an inability to judge;
reporting its frequency prevents a low false-positive rate from concealing
an absence of usable decisions. The score is an operational interface, not
a claim that heterogeneous methods share a probability scale. Comparisons
between clean and transformed conditions use paired uncertainty estimates;
the resampling units must reflect the corpus design.

The companion experiment runner records provenance and incrementally archives
individual scores and text. Failed runs retain partial evidence and a failure
status rather than appearing as complete experiments. Analysis tools can
recover transitions between detected, missed and neutral outputs from these
archives. Transformation quality is assessed separately from detector effects:
a fluent rewrite that changes content is not automatically evidence of a
successful meaning-preserving attack.

Task preparation occurs before the evaluation boundary. A writing task stores
the original assignment, required materials and provenance. A provider callback
produces a complete raw response, while the archive records the request,
configuration, output hashes and provider details. Replaying verified completed
requests does not call the provider again. A saved failure prevents automatic
retry; an exclusive writer prevents concurrent updates. Generation therefore
remains independent of dataset iteration and detector selection. The present
task object requires source material; other task types need explicit preparation.

Bounded-input models can use an explicitly named full-document adaptation.
Each native tokenizer defines nonoverlapping chunks; every character participates
in a character-weighted mean, including neutral chunks. The archive retains
spans, text, token counts and native details for each chunk. Cross-chunk context
is unavailable to the native model. These adapted ranking scores are distinct
from the underlying method's native document score and are not calibrated
authorship probabilities. Decision settings are fixed before testing.

The package builds as a wheel. An isolated wheel check exercised the matrix,
generation replay and full-document adapter with site packages disabled and no
optional model imports. The full test suite measured 409 passing tests. These
checks verify the documented software properties; they do not validate detector
performance. Details are retained in
`results/software_wheel-isolation_20261120-060233.json` and
`results/software_full-suite_20261120-063048.json`.

## Research impact statement

The developers have used the software in local studies of corpus length
differences, transformation sensitivity, learner-text comparisons and
threshold conventions. The retained experiments include unsuccessful
transformation-quality trials and technical failures, alongside completed
evaluation matrices. Their configurations, texts, scores and analyses provide
concrete evidence of research use within the project. They do not establish
external adoption or general detection validity.

The English-essay demonstration uses two verified text-only assignments from
ASAP2, separated by task into development and held-out use. Human source essays
and independent Qwen3-8B/Mistral7B responses share the original assignment and
reading passages. We retained 30 human reference essays and 30 responses from
each model for the held-out task, 90 distinct texts. The two balanced evaluation
views reuse the same human reference. Complete generations, natural termination
checks and 20 prespecified source/format reviews were archived before scoring.
These single AI-assisted reviews retain material misreadings and formatting
differences without filtering. Equal tasks do not imply equal factual quality,
length, semantic content or author independence. Collection dates and possible
source pretraining remain limitations. The frozen cohort is recorded in
`results/datasets/asap2_text_main_cases_v1/manifest.json`.

The registered matrix compares two adapted pretrained detectors and clean,
sentence-merge and instruction-rewrite conditions. Development rewriting found
linguistic damage and semantic drift, including an erroneous comparison of vote
counts instead of vote shares. Both transformations remain limited controls;
earlier failed fidelity qualifications are preserved. No successful practical
meaning-preserving humanizer is inferred from lower detector scores.
The completed matrix contains twelve cells, 720 accepted score records and 120
shared transformations. Under the fixed full-document adaptations, clean
Fast-DetectGPT-variant accuracy is 0.9333 for both generators, with AI recall 1.0,
human false-positive rate 0.1333 and abstention 0. HC3 has false-positive rate 0
and abstention 0, but recalls only 1/30 Qwen responses and 14/30 Mistral responses.
Its corresponding AUROCs are 1.0000 and 0.9956. The Qwen result exposes a distinction
between ranking and the transported operating point: all AI scores exceed all
human scores, while most remain below the unchanged 0.5 decision boundary.
We do not choose a new threshold using test labels. With 30 human essays,
HC3's zero observed false positives still has a Wilson 95% upper limit of 0.1135.

Transformation effects also require their denominators and actual edit coverage.
Sentence merging reduces Mistral-view accuracy by 8.33 and 11.67 percentage points
for the Fast-DetectGPT and HC3 adaptations, respectively; their pointwise paired
95% intervals are [1.67, 15.00] and [5.00, 20.00]. These intervals do not directly
test the difference between detectors. Qwen instruction rewriting leaves
Fast-DetectGPT accuracy unchanged, while 20/30 outputs differ only under a
declared whitespace/emphasis-markup rule. Four Mistral rewrites are exactly
unchanged. Low observed attack success therefore cannot establish resistance to
strong, meaning-preserving humanizers. Complete transitions also expose offsetting errors:
HC3 loses four previously detected Mistral responses after rewriting but recovers
two previously missed responses. The software reports conditional attack success
separately from net performance change.

These observations concern one fixed task, the chosen source labels and model
configurations. Text exchangeability and unknown author reuse limit uncertainty;
empirical bootstrap intervals at perfect-sample boundaries can be degenerate.
We make no universal generator ranking, demographic effect or causal style claim.
Complete tables and source keys are in `docs/essay_matrix_report.md`; measured
estimates come from
`results/asap2-text_two-generators_two-detectors_analyzed_20261120-065606-193867.json`
and the `results/asap2-text_two-generators_rewrite-change-profile_20261120-065815.json` record.

Archive-only validation reconstructs chunk coverage, shared transformations and
classification counts, including a separate pairwise AUROC recount. A process
interruption preserved all transformations for replay under explicit local-only
inference settings; the 186 overlapping scores match exactly. The completed
analysis ran from the built package core with site packages disabled and no model
imports. This demonstrates later analysis reuse on actual evidence. Acceptance is
recorded in `results/asap2-text_two-generators_acceptance_20261120-065815.json`.

A local portable example includes the core wheel, byte-preserved input/score/
transformation archives and an isolated replay entry point. Explicit artifact
locations decouple historical provenance paths from the new filesystem while
retaining the original hashes. A fresh offline wheel installation in a directory
with spaces and Unicode, outside the repository and without site packages,
reproduced all 630 checked numerical values including interval endpoints exactly.
Guards recorded no model imports, network attempts or original-repository reads;
deliberately altered evidence was rejected. This author-side macOS check supports
archive portability, rather than external usability, cross-platform validation or
regeneration of model outputs. Build instructions and trial protocol are in
`docs/portable_essay_demo.md`, with measured evidence in
`results/software_portable-relocation_20261120-092504-086854.json`.

An externally returned, user-supervised Codex run installed the wheel and replayed
the archive on Linux x86_64 with Python 3.12.14. First installation and replay logs
both report exit zero. All 630 checked values match within the frozen tolerance;
15 Wilson endpoints differ by at most 1.11e-16, with other values and discrete
fields unchanged (`results/usability/external-codex-20261121/review.json`). The
physical host OS, strict isolation and user identity were not independently
verified. Human feedback relayed separately from agent explanations requested
plain-language metrics and observed-count examples; subsequent summaries show
numerators and denominators reconstructed from saved labels and scores. This is
one assisted first-use report and a feedback-driven revision, not unassisted use,
a controlled usability study or broad adoption. Direct quotation permission
remains unspecified.

## AI usage disclosure

Generative AI assistants, including OpenAI Codex, have assisted with software
development, tests, experimental execution, analysis, documentation and this
draft. AI-assisted assessments of transformation quality are recorded as such
and are not described as human annotations. The maintainer supplied the
research goals and made the recorded scope choices.

Before submission, the authors must complete the tool/model-version record,
confirm the actual scope of assistance, and supply an accurate statement of
human review and responsibility. This draft does not assert that all
AI-assisted outputs have already received human review.

## Remaining work before submission

- Broaden the related-tool component inspection if needed for editorial questions;
  the present check is not a complete installed-platform comparison.
- Complete human review of the feedback-driven summary revision; retain the
  external Codex-assisted trial's scope and avoid unassisted-use claims. Confirm
  participant details and permission before any public quotation of feedback.
- Broader platform/host checks remain optional follow-up; the returned Linux
  execution environment does not establish its physical host operating system.
- Replace draft-status passages with verified facts; finalize author metadata,
  citations, acknowledgements and the AI disclosure with the human authors.
- Verify actual public-development history, release and archival readiness under
  the official policies current at submission. Publication is a maintainer action.
