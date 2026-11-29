# humanizer-bench

A small Python framework for measuring AI-text detector performance before and after rewriting. Detectors, attacks, datasets, and metrics are separate interfaces. An attack is computed once per corpus and its exact outputs are shared across detector backends. Human controls are not rewritten.

This source release includes the final cross-prompt essay study methods, text-free saved scores, quality measurements, and the scripts for the eight final manuscript figures. It does not distribute model weights, human essays, AI responses, manuscript files, or rendered figures.

## Install and use the software

Python 3.10 or newer is required. The core has no third-party runtime dependencies.

```sh
python -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/humanizer-bench --version
.venv/bin/humanizer-bench --list
```

Supply your own labeled JSONL with one object per line. Required fields are `row_id` (consecutive integers beginning at zero), `text` (nonblank string), `label` (integer 0 for human or 1 for AI), `source` (nonblank string), and `text_sha256` (SHA256 of the exact UTF-8 text). Supply the SHA256 of the complete file separately.

```sh
.venv/bin/humanizer-bench --input /absolute/path/corpus.jsonl --input-sha256 EXPECTED_FILE_SHA256 --detector heuristic --attack sentence_merge --json
```

There is no bundled demonstration dataset or implicit default corpus. The Python API accepts any repeatable `BaseDataset` that yields `Example(text, label, source)` objects. Use `run_matrix(detectors, attacks, dataset=your_dataset)` for shared-input comparisons.

Model-backed components load dependencies lazily. Install `.[models]` for general use, or the separately pinned inference requirements below for the archived study configuration. Additional component parameters are available through the Python API.

For new scoring calls, `ValidatedDetector` reports blank, too-short, or unscorable input with `UnscorableInputError`; it does not substitute a numeric score. A successful score of 0.5 is a valid score. The frozen study replay retains its original decision and aggregation rules so that its saved results do not change. The Fast backend in this study is a DistilGPT2 analytic-criterion surrogate, not the model configuration evaluated in the Fast-DetectGPT paper.

## Recompute the saved study results without models

Use Python 3.10-3.12 for the pinned analysis and figure environments (verified locally with Python 3.12). Run these commands from the source checkout, not from an installed wheel alone.

```sh
.venv/bin/python -m pip install -r experiments/flagship/requirements-analysis.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.flagship.analyze --verify --out /absolute/path/new-analysis.json
```

The command verifies the ten numeric input files against `results/flagship/SHA256SUMS`, reconstructs the frozen views and source-level pairs, checks the development order statistics, and recomputes 504 result cells, 336 rewrite contrasts, and 336 threshold contrasts. It compares all derived scalars, including interval endpoints, with the frozen results at relative/absolute tolerance 1e-12. Output files must not already exist.

The study has two held-out prompts, 60 human controls per prompt, and 180 clean AI responses per prompt from three generator families. Each AI response also has a sentence-merged and a paragraph-rewritten variant. This yields 1,200 held-out text variants, 4,800 detector scores, and 7,547 scored chunks. The separate development set contains 60 humans and 240 detector scores. Shared humans are not additional independent samples when repeated in multiple reporting views.

Counts use Wilson 95% intervals. AUROC and paired differences use the frozen class-stratified bootstrap with 4,000 draws and seed 0. The bootstrap resamples humans and AI examples separately and uses the same resampling indices within paired contrasts. Development-fitted operating points are not population FPR guarantees. The smaller Car-Free Cities view is nested in the larger cohort and is descriptive, not an independent replication.

| File under `results/flagship/` | Contents |
|---|---|
| `sample_index.csv` | 1,200 stable sample IDs, pair IDs, labels, hashes, lengths, and nested-view indicators |
| `document_scores.csv` | 4,800 final document scores and aggregation fields |
| `chunk_scores.csv` | 7,547 scores, character spans, and token counts, without chunk text |
| `development_scores.csv` | 240 development scores |
| `thresholds.json` | Full-precision frozen operating points and order-statistic definitions |
| `quality_metrics.jsonl` | 720 numeric edit, semantic, and fluency measurements |
| `meaning_audit.csv` | Numeric/categorical audit of 20 source-rewrite pairs, without free-text notes |
| `expected_results.json` | Frozen derived statistics for numerical verification |
| `human_selection.csv` | 180 publisher human-source IDs and hashes, including development |
| `figure_values.json` | Only the final appendix's historical comparison points and first/full-chunk summary values |
| `SHA256SUMS` | Hashes of the ten numeric data files |

## Generate the final figures

```sh
.venv/bin/python -m pip install -r experiments/flagship/requirements-figures.txt
.venv/bin/python scripts/plot_final_figures.py --out /absolute/path/new-final-figures
```

The output directory must be new and outside the source checkout. The script writes Figures 1-5 and A1-A3 as PNG, PDF, and SVG, plus the numeric values attached to plotted data artists. It reads no private directories or previous figure images and performs no inference. It retains all 20 rated pairs in Figure 5, encoded by meaning rating, with token dissimilarity and MiniLM cosine in the two columns. The appendix includes the final historical-cohort comparison points, not old figure files.

CairoSVG requires the Cairo system library for the architecture diagram conversion. On Linux, install the distribution's Cairo runtime, for example `libcairo2` on Debian/Ubuntu. On macOS, install Cairo through your package manager. If it is not found automatically, set `DYLD_FALLBACK_LIBRARY_PATH` to that installation's library directory when invoking the script. No system library is bundled here.

The portable default font is Matplotlib's bundled DejaVu Sans. To use the manuscript's Arimo typography, obtain `Arimo-Regular.ttf` and `Arimo-Bold.ttf` under their upstream license and pass `--font-dir /absolute/path/arimo`. Data coordinates and intervals do not depend on the font; exported image bytes can differ between fonts, rendering libraries, and platforms.

## Run the model-backed study methods

Saved-score reanalysis above is the reproducible default and needs no text. Re-running detectors on the exact original AI inputs is not possible from this release because those AI texts are deliberately not distributed. Regeneration is a new model run and is not promised to reproduce the original text byte-for-byte across platforms.

The final generation and paragraph-rewrite workflow uses MLX on Apple Silicon with Metal. Detector and quality models use PyTorch on CPU. Use a separate Python 3.12 environment for this heavier workflow and install `experiments/flagship/requirements-inference.txt`. `models.json` records model IDs, immutable revisions, inference versions, and stopping parameters. `protocol.json` records task-material hashes, seed schedules, rewriting prompts, pairing, and quality rules. The inference requirements distinguish the archived inference versions from the separately verified saved-score environment.

Download each required model snapshot at the exact `model_id` and `revision` in `models.json` into the normal Hugging Face cache before scoring. For example, call `huggingface_hub.snapshot_download(model_id, revision=revision)` during setup after checking that model's license. Classifier scoring and quality loading use the local cache only. Do not place weights in the source tree or add them to Git.

Human-source preparation uses the publisher's [ASAP 2.0 repository](https://github.com/scrosseye/ASAP_2.0) at revision `060ab225ca0984c0bf43ff222bf6bb2bc6195b6f`. Obtain `ASAP_2_Final_github_train.zip` separately. Its SHA256 is recorded in `protocol.json`. The publisher's train partition supplies both this study's development and held-out prompt cohorts; “held-out” here does not mean the publisher's password-protected test partition.

```sh
.venv-inference/bin/python -m experiments.flagship.prepare_inputs --csv /absolute/path/ASAP_2_Final_github_train.zip --out /absolute/path/new-human-inputs
```

This recovers the selected 60 development humans and 120 held-out humans by ID and checks each exact text hash. No demographic columns are exported. To regenerate AI responses, also prepare a local task JSONL with `task_id`, `instruction`, and `source_text` from the publisher's source-material PDFs. The Electoral College and Cars source text used `pdftotext -layout`; the scanned Venus article used visually corrected transcription. `prepare_inputs --tasks /absolute/path/tasks.jsonl` validates instruction and source-text hashes before generation. This release does not include the copyrighted reading passages or a replacement OCR transcript, so obtaining and matching those task materials is an explicit separate step.

```sh
.venv-inference/bin/python -m experiments.flagship.generate --tasks /absolute/path/tasks.jsonl --generator qwen --out /absolute/path/new-qwen-run
.venv-inference/bin/python -m experiments.flagship.rewrite --input /absolute/path/new-qwen-run/qwen_clean.jsonl --condition sentence_merge --out /absolute/path/new-merge-run
.venv-inference/bin/python -m experiments.flagship.rewrite --input /absolute/path/new-qwen-run/qwen_clean.jsonl --condition instruct_paraphrase_v2b --out /absolute/path/new-v2b-run
.venv-inference/bin/python -m experiments.flagship.score --input /absolute/path/new-human-inputs/test_humans.jsonl --input /absolute/path/new-qwen-run/qwen_clean.jsonl --input /absolute/path/new-merge-run/sentence_merge.jsonl --input /absolute/path/new-v2b-run/instruct_paraphrase_v2b.jsonl --detector fast --out /absolute/path/new-fast-scores
.venv-inference/bin/python -m experiments.flagship.quality --clean /absolute/path/new-qwen-run/qwen_clean.jsonl --rewrites /absolute/path/new-v2b-run/instruct_paraphrase_v2b.jsonl --out /absolute/path/new-quality-run
```

Repeat generation for `mistral` and `gemma`, and scoring for `hc3`, `radar`, and `desklib`, sharing the saved clean/rewrite files. Every runtime stage writes exclusive, content-hashed checkpoints outside the checkout. Completed checkpoints can be reused only when their identity and content hashes agree. Failed checkpoints remain failed and require inspection and a new output directory, not silent retries. New run outputs must not replace the frozen published scores.

## Verification and licensing

Public CI builds the distributions, checks the installed software, recomputes the saved statistics, and generates the final figures. The legacy required status name `all tests` is retained for branch-protection compatibility; it now aggregates those public verification jobs, not the private development regression suite. This release does not publish that suite or make a model-backed CI claim.

The existing [MIT license](LICENSE) is preserved. Models and upstream corpora retain their own terms. See [third-party notices](THIRD_PARTY_NOTICES.md). The manuscript is distributed separately and its license is not assigned here.
