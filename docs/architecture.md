# Architecture

humanizer-bench is built around four small interfaces. Everything else — the CLI, the
evaluation loops, the result tables — is glue that only ever talks to these four
contracts. That is what makes a new detector (or attack, or dataset) a ~40-line subclass
rather than a change to the framework.

## The pipeline

```
  ① Dataset  ──▶  Example(text, label, source)
                      │
                      ▼
  ② Attack   ──▶  rewritten text            (applied to AI-labeled texts only)
                      │
                      ▼
  ③ Detector ──▶  machine-oriented bounded score ∈ [0, 1]
                      │
                      ▼
  ④ Metrics  ──▶  accuracy, FPR, attack-induced drop
```

## The four contracts

| Part | Base class | Implement | Contract |
|------|-----------|-----------|----------|
| Dataset | `BaseDataset` | `__iter__()` | Yields `Example`s. Must be **repeatable**: iterating twice yields the same data. |
| Attack | `BaseAttack` | `transform(text) -> str` | Returns a transformed string. Intended humanizers need separate meaning/readability checks; a control may fail those checks. Stochastic implementations must expose reproducible settings. |
| Detector | `BaseDetector` | `score(text) -> float` | Returns a bounded machine-oriented score in `[0, 1]`, not necessarily a calibrated probability. `predict()` and `score_batch()` come from the base class. |
| Metrics | — (plain functions) | — | `metrics/core.py`; take `(y_true, y_pred)` sequences. |

Two conventions that are easy to miss:

- **Input status is explicit in checked calls.** Use `ValidatedDetector` or
  `score_checked` for new evaluations. Blank, too-short, or otherwise unscorable
  inputs raise `UnscorableInputError` rather than returning a placeholder score.
  A successful score of `0.5` is valid. A score equal to the decision threshold
  receives the negative tie-break under the strict `>` rule. Legacy scoring and
  frozen experiment replay retain their historical numeric conventions.
  See [input validation](input_validation.md) for the interface and its scope.
- **Attacks only touch AI-labeled texts.** This is the realistic threat model: an
  adversary launders machine text. Human texts pass through untouched, which keeps the
  false-positive rate meaningful before and after an attack.

## Evaluation loops

`runner.py` has two entry points:

- **`run(dataset, attack, detector)`** — one detector, one attack. Returns a `RunResult`
  with clean accuracy, attacked accuracy, their difference (`drop`), and clean FPR.
- **`run_matrix(detectors, attacks, dataset)`** — every detector × attack pair.

`run()` is a thin 1×1 wrapper over `run_matrix()`, so there is exactly one evaluation
code path. Inside `run_matrix`, each attack rewrites the corpus **once** and the
rewritten texts are shared across detectors. Two reasons: every detector is judged on
byte-identical inputs, and an expensive attack (back-translation, paraphrasing) does not
re-run per detector.

## Registry and CLI

`registry.py` maps short names to classes (`"heuristic"` → `HeuristicDetector`). The CLI
resolves `--detector`/`--attack`/`--dataset` names through it, so a registered component
is immediately available from the command line and in `humanizer-bench --list`. A new
component can be supplied directly to the Python API. The companion experiment
runner also accepts call-local constructor mappings, without a registry edit.
The teaching CLI/registry remain a separate existing entry point; they do not
define the research workflow or require every research component to be registered.

`--json` emits the same results as a machine-readable object instead of a text table, so
downstream analysis (the eventual heatmap figure) does not have to parse the aligned
columns. Each entry carries `drop` explicitly rather than leaving it to be recomputed —
`dataclasses.asdict` would omit it, since it is a property on `RunResult`.

## Optional dependencies

The core package imports nothing outside the standard library, so `pip install
humanizer-bench` stays cheap and the offline demo always runs. Components that load a
language model import `torch`/`transformers` lazily through
`humanizer_bench._deps.require()`, which turns a missing install into one actionable
message. See [CONTRIBUTING.md](../CONTRIBUTING.md#model-backed-components).

## Why this shape

The software measures how detector performance changes across corpora, generators
and interventions. Running every detector on identical clean/transformed inputs
supports controlled comparisons; it does not establish which signal caused an
effect. Score changes, abstention and transformation quality are separate evidence.
The framework uses existing detectors and metrics, without requiring detector training.

## Preparation and evidence outside the four contracts

`WritingTask` and `generate_to_archive` freeze task/material requests and actual
provider outputs before dataset iteration. Request/config/output hashes, exclusive
writes, verified replay and retained failed requests prevent a change of detector
from regenerating the corpus. This preparation layer currently requires source
material and does not certify response correctness or human authorship.

`scripts/run_experiment.py` records effective settings and provenance, then saves
original/transformed text and every detector/condition/example score incrementally.
Complete rewrite archives can be replayed without loading attack models. Failed
runs keep their partial artifacts with a failure status. Study-specific analyses
verify archives and reconstruct comparisons without inference. Companion scripts
are used from the source checkout; the installed package supplies the core API.

`FullTextDetector` is an explicitly named adaptation of bounded-input detectors.
It splits under each native tokenizer, covers every character without overlap,
and averages chunk scores by character count, retaining neutral chunks. Archives
include spans,text,token counts,native details and neutral-character fraction.
Cross-chunk context is not available to the native model; these adapted scores
are not claimed to be its published native document-level method.
Checked full-document calls require every chunk to be scorable and report the
failing span explicitly. They do not substitute a score for an unscorable tail.
The historical aggregation path remains available for archive compatibility.

Paired condition differences use shared bootstrap indices. Corpus-specific
strata can preserve their original group sizes; independent generator responses
are not semantic pairs. Conditional attack success excludes human examples and
machine examples already missed before transformation. The resampling unit,
threshold, operational abstention and transformation-quality limits must accompany
each study. See `docs/python_workflow.md` and the frozen study protocols.
