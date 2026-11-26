# Python workflow: frozen source text, shared rewrites, reusable scores

For new evaluations, use the [explicit input-validation interface](input_validation.md).
It reports unscorable inputs as errors, separately from numerical detector scores.

This guide describes the local research API. The teaching CLI and registry are
not needed. The evaluation core uses the standard library; model adapters load
their optional dependencies only when invoked. Dataset/model licences still
govern the source material. The companion scripts live in the source checkout.

## Choose the experimental question

A dataset produces repeatable `Example(text, label, source)` objects. Labels
are0 for human and1 for machine; source identifies the original item. Keep
task instructions, reading materials, population and preparation decisions in
an accompanying frozen manifest. Similar topics alone do not establish equal
writing tasks. Fresh AI output should see the task/material, not the human answer.
Use exact model revisions and complete generation settings.

The task-generation layer precedes the four evaluation contracts:

```mermaid
flowchart LR
  T[Task and source materials] --> G[Generator callback]
  G --> F[Frozen generation archive]
  H[Human corpus] --> D[Repeatable labelled dataset]
  F --> D
  D --> A[Shared AI-only transformations]
  A --> S[Detector scores]
  S --> R[Metrics and archive-only analysis]
```

`WritingTask` and `generate_to_archive` do not depend on a particular inference
provider. A callback accepts a JSON-compatible request containing task,model,seed
and returns an object with nonblank `text` and optional provider details.
`MlxTaskGenerator` supplies a tested local implementation. External inference
was not used in this example; another provider needs its own termination,
reproducibility and provenance checks. The archive validates request/output
hashes, skips verified completed requests on an unchanged resume, and prohibits
automatic retry of a saved failure. It does not check semantic correctness.

```python
from humanizer_bench.generation import WritingTask, generate_to_archive

task = WritingTask(
    task_id="corpus:original-task-id",
    instruction=original_assignment,
    source_text=complete_required_materials,
    provenance=source_manifest,
)
records = generate_to_archive(
    [task], provider_callback, "results/my-study.generations.jsonl",
    model=complete_model_configuration, seeds=[100, 101],
)
```

This is an integration template: variables denote the researcher's actual
materials and provider, not a runnable source-free experiment. A `source_text`
is currently required; prompt-only tasks need an explicit preparation decision.

## Evaluate a frozen corpus through the API

Use `SavedCorpusDataset(path, sha256)` for a local JSONL archive. Each row has
sequential integer `row_id`, `text`, binary `label`, nonblank `source`, and
`text_sha256` (SHA256 of its exact UTF-8 text). Additional task/model metadata
is retained in the frozen file. The loader checks file hash, text hash and labels.
Keep physical LF record framing; Unicode characters inside text are preserved.

`run_matrix(detectors, attacks, dataset=...)` accepts component instances.
Each attack starts from clean machine text and is executed once per item,
with its outputs shared across all detectors. Human controls stay unchanged.
For reconstructable evidence, use `scripts.run_experiment.run_experiment`:

```python
from scripts.run_experiment import run_experiment
from scripts.essay_components import component_factories

result_path = run_experiment(
    frozen_config,
    results_dir="results/my-study",
    component_factories=component_factories(),
    study_metadata={"task_manifest": task_manifest_reference},
)
```

For a fully local model run, download the pinned models separately, then set
`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`,
`DISABLE_SAFETENSORS_CONVERSION=1` and `HF_HUB_DISABLE_TELEMETRY=1` in the
fresh inference process before importing model libraries. The registered essay
entry point enforces this policy and rejects an already imported online Hub.
This also disables the model library's optional background conversion service.
These flags apply only to that process; they do not change global configuration.

Call-local factories map dataset/detector/attack names to constructors, so a
new component does not require a registry edit. The runner records effective
constructor defaults, factory source hashes, study metadata, git state, model
identifiers and library versions. It incrementally saves a `.scores.jsonl`
row for every item/detector/condition and a `.rewrites.jsonl` row per transformed
AI item. Summaries carry archive hashes and completeness/count information.
Failures retain partial archives and an error, rather than a completed status.
Read/write result paths are local. Avoid same-minute output-name collisions
by using separate directories for independent cases.

The recorded essay example uses two balanced60-item views with the same30
human controls. These are90 unique source instances, not120 independent texts.
The prepared files and original generation references are listed in
`results/datasets/asap2_text_main_cases_v1/manifest.json`. Its exact study
parameters are in `scripts/configs/essay_matrix_qwen.json` and
`scripts/configs/essay_matrix_mistral.json`. The Qwen offline replay adds
`reuse_rewrites_from` in `scripts/configs/essay_matrix_qwen_offline_v2.json`;
the original interrupted run and every saved rewrite remain preserved.
The registered local entry point
is `python -m scripts.run_essay_matrix qwen` (then `mistral`), from the checkout.
It performs real inference: do not rerun it merely to ask another analysis question.

## Scores, thresholds and full documents

Scores are oriented toward machine text; they are not comparable calibrated
probabilities across detector families. A decision uses a fixed threshold
selected before test scoring. Different detectors can have different native
decision mappings. New unlabeled inputs do not supply evidence for threshold
retuning. The essay example transports existing settings without new calibration.
Exact0.5 is the library's operational no-evidence value, with strict `>` for
an accusation. Always show abstention beside FPR and accuracy.

`FullTextDetector` adapts a bounded detector using contiguous nonoverlapping
chunks under that detector's own tokenizer. Supply a token counter including
all special tokens and a compatible native input budget. All characters remain
covered. Character-weighted chunk means include neutral scores, while each
chunk's text,spans,token count,score and native details remain in the archive.
An evidence-bearing arithmetic tie is distinguished from all-neutral evidence.
Name the adaptation explicitly; it is not the native detector's original
document-level method. Different tokenizers can produce different boundaries;
the native model does not retain context across chunks.

## Reanalyze without models

```python
from scripts.analyze_essay import analyze

report = analyze(
    {"qwen": qwen_summary_path, "mistral": mistral_summary_path},
    results_dir="results", n_bootstrap=4000, seed=0,
)
```

This specific two-generator analysis loads only archived evidence. It verifies
file/text hashes,declared conditions,source labels,chunk coverage and reconstructed
scores; it does not load tokenizers or weights. It checks unchanged/shared human
controls by source ID. It reports classification rates,AUROC,abstention,word/character
distributions,chunk use,paired clean-minus-attack differences and conditional
attack success (eligible clean-detected AI only). Separate generator responses
are independently resampled, not paired by row index. Wilson intervals preserve
uncertainty even for zero observed errors. Intervals are pointwise and describe
one fixed task under text-row exchangeability, not general performance on all essays.

Retain technical failures and report transformation quality separately. Readable
text can change meaning; a lower detection rate alone does not establish a useful
humanizer. Same-task generation can differ in factual accuracy,format and length.
The essay protocol therefore treats the historical unqualified Qwen rewrite
as a quality-limited control and makes no pure-style or broad model-ranking claim.

The completed local example is interpreted in `docs/essay_matrix_report.md`,
with source keys in `paper/essay_evidence.md`. Its accepted matrix has720 score
rows and120 shared rewrites for90 unique original texts. For convenience, six
condition-specific scoreJSONLs (120 rows each, retaining both detectors) are
listed in `results/essay-demo-exports/20261120-065815/manifest.json`. Original
combined archives remain canonical. No generation or scoring is needed to filter
these saved rows or recompute classification metrics. New detectors or changed
input text still require scoring.

### Portable archive replay

The local portable example bundles the core wheel, original input/score/rewrite
archives, unchanged reference results, two existing figures and an isolated replay
entry point. No model extra is installed. On macOS/Linux with Python3.10+ and pip,
extract the bundle, enter its `humanizer-essay-demo` directory and follow
`START_HERE.md`: install the local wheel with `--no-index --no-deps --target installed`,
then run `python3 -I -S trial.py`. Each attempt writes a new receipt and complete
analysis under `outputs/`, including failures. Nothing is uploaded.

For Python API use with relocated files, supply **locations**, preserving the
original experiment JSON bytes and its expected artifact hashes:

```python
analyze(cases, artifacts={
    "qwen": {"scores": moved_qwen_scores, "input": moved_qwen_input},
    "mistral": {"scores": moved_mistral_scores, "input": moved_mistral_input},
}, results_dir=output_directory, n_bootstrap=4000, seed=0)
```

The new analysis records actual resolved artifact paths and hashes, plus the
analyzer's source hash. Outside a Git checkout its `git_commit` is null. Original
model/seed/threshold/version provenance remains in the unchanged source summaries.
Relocation never overrides expected content hashes. `trial.py` also checks shared
rewrites, installed-core hashes and every archived estimate/interval endpoint.
It replays evidence, rather than rerunning inference or the historical registered
source Gate. See `docs/portable_essay_demo.md` for the local build/check evidence
and independent-user protocol. The initial author-side check established only
local macOS relocation; the subsequent external execution is described below.

The first returned Codex-assisted trial is now archived under
`results/usability/external-codex-20261121/`, including immutable return ZIP,
agent report/logs, separately relayed human feedback and `review.json`. Its Linux
execution environment reproduces the archived analysis within the existing
tolerance; the physical host OS and strict isolation were not verified. This is
assisted archive replay, not new model inference or an unassisted usability study.
The human request for clearer rates is implemented in newly generated summaries:
FPR/recall/abstention show measured numerators and denominators, followed by a
bilingual glossary and a count-based example. Counts are recomputed from saved
labels/scores and checked against the analysis, not rounded back from rates.
