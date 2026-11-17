# AGENTS.md

Instructions for coding agents working in this repository.

## What this is and what it is doing now

`humanizer-bench` measures two failure modes of AI-text detectors: missing machine text
that has been rewritten to evade detection, and falsely flagging human writers.

**Treat this as a standalone research project.** The goal is a paper with real measured
content. The existing code is a starting point, not a specification: the CLI, the README
and the registry describe what was built for a teaching exercise, and none of them is a
requirement on your work. If something there is in the way, go around it.

**Everything stays local.** Work on local branches. Do not push, do not open pull
requests, do not use `gh`. The maintainer decides later what goes to the remote. Network
access is for downloading corpora and models, nothing else.

The plan is `docs/sprint.md`; read it after this file. `docs/architecture.md` is the
authority on the four interfaces. `docs/decisions.md` records decisions already paid for
once; read it before changing an existing convention.

## State

- `main` at `074af86`. `pytest -q` gives **103 passed**.
- Shipped: heuristic + GPT-2 perplexity detectors; sentence-merge, noise, MarianMT
  back-translation attacks; toy, HuggingFace mixed, JFLEG (`nonnative`) datasets;
  accuracy, FPR, precision/recall/F1, ROC-AUC, bootstrap CIs, paired bootstrap,
  abstention rate.
- Measured costs: a detector pass is roughly 31 ms per text, back-translation roughly
  1.1 s per text, and `run_matrix` rewrites each corpus once and shares it across
  detectors. Compute is not the constraint at the scale this paper needs.

## Setup

Every shell command you run starts in a fresh shell. `source .venv/bin/activate` does
**not** carry over to your next command, so activation is useless here and a bare `pytest`
exits 127. Call the virtualenv by absolute path in every command:

```bash
.venv/bin/python -m pytest -q              # expect 103
.venv/bin/python -m pytest -m "not models" # fast path while developing
.venv/bin/python -m pytest -m models       # the model-backed tests, needs the extra below
.venv/bin/python -m pip install -e ".[models]"   # torch/transformers, for real experiments
.venv/bin/python scripts/run_experiment.py ...   # same rule for every script
```

The virtualenv is Python 3.12 and already built. The same applies to `cd`: it does not
persist either, so write paths relative to the repository root or absolute.

## Run experiments through the Python API, not the CLI

`registry._build()` constructs components with `cls()` and no arguments, so the CLI is
pinned to 50 examples per corpus and can never set `with_control=True`. Do not fix that
this week. The Python API already takes everything you need:

```python
load_hf_dataset(ai_dataset=..., human_dataset=..., split=..., limit=...,
                ai_text_field=..., human_text_field=...)
NonNativeDataset(split=..., limit=..., with_control=...)
run_matrix(detectors, attacks, dataset=..., threshold=..., with_ci=...,
           n_bootstrap=..., ci_seed=...)
```

Two consequences worth knowing. The current Hub client rejects the loader's default
unqualified `ag_news` identifier, which you avoid by passing a namespaced id yourself.
And the default pairing of `tatsu-lab/alpaca` against `ag_news` puts instruction responses
against news articles, which is a genre and length confound; see `docs/sprint.md` P1.

## Results discipline

This decides whether the paper can be written at all. Your session will be compacted and
your scrollback will be lost. Only files survive.

- **Every experiment writes a JSON file under `results/`.** Nothing that exists only in
  terminal output counts as a result.
- Each file must be self-describing: detector, attack and dataset names, the corpus size
  actually used, split, seed, threshold, model identifiers, library versions
  (`torch`, `transformers`, `datasets`), wall-clock seconds, UTC timestamp, git commit.
  A result whose configuration you cannot reconstruct from the file alone is unusable.
- Name files `results/<dataset>_<detectors>_<attacks>_<YYYYMMDD-HHMM>.json`.
- **The paper quotes `results/` and nothing else.** Never a number from memory or from a
  session summary.
- Log failures too. An experiment that crashed or returned something implausible is
  evidence about the tool and belongs in `results/` with the error recorded.

## Conventions that are settled

Each was decided after getting it wrong once. Changing one is a design decision; raise it
rather than refactoring it away. Reasoning is in `docs/decisions.md`.

1. **`0.5` means "no evidence", not "50% likely AI."** `BaseDetector.predict()` uses a
   strict `>`, so an abstention is never counted as an accusation.
2. **Report `abstention_rate` beside every FPR and accuracy.** Abstentions stay in the
   denominator, so a corpus the detector cannot judge otherwise yields a confident
   looking number.
3. **Tests assert properties, not numbers the implementation happens to produce.** Run a
   new test against the unfixed code first: if it passes there, it tested nothing.
4. **Differences measured on the same examples need a paired bootstrap**
   (`bootstrap_ci_diff`). Subtracting marginal intervals runs about 2.5x too wide.
5. **Comparisons need matched controls.** Two different corpora confound the effect with
   topic, genre and length; sentence length alone once separated two corpora at 0.92
   accuracy. This applies to the main benchmark set too, not only to the JFLEG study.
6. **The core package imports only the standard library.** Model dependencies load lazily
   through `humanizer_bench._deps.require()` inside the method that needs them.

## Traps

- **Pairing by index.** `NonNativeDataset(with_control=True)` emits a learner sentence
  followed by its rewrite, but an unpaired learner is still emitted. Zipping two split
  lists misaligns everything after the first gap: it produced 30.6% where the real figure
  is 12.2%. Pair by adjacency and the `:corrections` source tag.
- **`math.exp` overflow.** It raises past ~709, reached by a perplexity above ~8,900 on
  real misspelled input. `perplexity.py` uses a two-branch stable logistic; do not
  collapse it back to one expression.
- **Model-backed tests are marked `@pytest.mark.models`** and skip without the extra. A
  green `pytest -q` does not mean they ran.

## Reporting

Run `.venv/bin/python -m pytest -q` before handing work back; it must not drop below
the count on `main`.
Report the number you measured, not the number you expected. If a result is implausible,
say so rather than rounding toward the expected answer. Do not describe work as verified
unless you ran the verification.

Do not add AI attribution trailers to commit messages. No `Co-Authored-By`, no
"Generated with". `git add` takes explicit paths; never `-A`, `.`, `-u`, or `commit -a`.
