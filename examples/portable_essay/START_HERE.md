# Offline essay demonstration

This local trial bundle shows how humanizer-bench reuses archived text scores for
analysis. It contains **90 distinct source texts, 720 scores and 120 rewrites**:
30 shared human essays, 30 Qwen responses and 30 Mistral responses to one assignment,
two full-document detector adaptations and three conditions per generator.

You need Python **3.10 or newer**, with pip. No GPU, model weights, access token,
Git checkout or network connection is required. This is an archive replay, not
new generation, detector scoring or semantic-quality certification.

## Run on macOS or Linux

Extract the zip completely. Open a terminal in the extracted
`humanizer-essay-demo` directory (the one containing this file and `bundle.json`).
Use a fresh extracted directory; no environment activation is needed.

```sh
python3 --version
python3 -m pip install --no-index --no-deps --no-cache-dir --disable-pip-version-check --target installed wheels/humanizer_bench-0.0.1-py3-none-any.whl
python3 -I -S trial.py
```

The install reads only the bundled wheel and writes to `installed/` in this folder.
`-I -S` isolates the replay from environment variables, user site packages and
Python startup customization. A modern pip with local `--target` support is needed;
pip is not bundled. If pip is absent, record that setup obstacle before installing
it using your usual Python installation method. There is no model extra to install.

On Windows, replace each `python3` above with `py -3`; that command route is provided
for convenience and has not been verified on Windows. The target first trial is
macOS/Linux with a Python-familiar user.

## Read the output

A successful run prints `PASSED: .../outputs/<timestamp>/trial_receipt.json`.
That directory also contains:

- `summary.md`: all 12 result cells, including accuracy, FPR, recall, AUROC and abstention;
- `asap2-text_...analyzed_....json`: complete recomputed metrics, bootstrap and Wilson
  intervals, lengths, paired differences and generator contrasts;
- `trial_receipt.json`: file integrity, counts, execution environment and comparison
  with the accepted archived analysis, including all interval endpoints.

Allow a few minutes on a laptop: the default recomputes 4,000 bootstrap draws.
It does not load or download models. Rerunning creates a new timestamped directory.
The human controls are shared across generators and unchanged by attacks.
FPR is the fraction of human texts flagged as AI; recall (TPR) is the fraction
of AI texts flagged as AI. AUROC measures score ranking across possible cutoffs,
whereas accuracy uses the frozen cutoff. Abstention is an explicit no-evidence
score, retained in the denominator. The full analysis includes paired uncertainty
intervals for accuracy changes and separate Wilson intervals for FPR and recall.
The table now shows **actual counts beside rates**, such as `rate (false positives /
human texts)` and `rate (detected AI / AI texts)`. Below it, a bilingual glossary and
an example drawn from this run explain the human-error count, clean AI detection
and detection after each rewrite. These counts are reconstructed from saved labels
and scores, not invented examples or integers rounded back from displayed rates.

If a run prints `FAILED`, read the message and receipt. Keep the output and report
the exact command and error in `feedback.json`, made by copying
`feedback.template.json` and editing the copy. Do not edit the evidence or template
to make the check pass. A failure before
the script starts, such as unavailable Python, will not produce a receipt; record
it manually. No file is uploaded or sent anywhere.

## Inspect or extend

`bundle.json` maps short local filenames to roles and lists SHA-256 hashes.
`data/<generator>/` has the original summary, input, score and shared-rewrite JSONLs.
Rows retain labels, source IDs, text hashes, scores, decisions and full chunk details.
To inspect just the four identifying fields of one saved row, run the following
from `humanizer-essay-demo` (use `py -3` instead of `python3` on Windows):

```sh
python3 -I -S -c "import json; r=json.loads(open('data/qwen/scores.jsonl',encoding='utf-8').readline()); print(json.dumps({k:r[k] for k in ('source','label','detector','condition')},ensure_ascii=False,indent=2))"
```

`source` identifies the source record; `label` is the corpus label (0 human, 1 AI);
`detector` names the scoring method; `condition` identifies clean or transformed
input. This command prints no essay text. To inspect a different generator, use
its corresponding `data/<generator>/scores.jsonl` file.
The original summary bytes retain historical paths; explicit verified locations in
the manifest make those historical paths unnecessary for replay. Do not rewrite them.

`scripts/analyze_essay.py` calls the installed Python metrics API; `trial.py` supplies
the relocated artifacts and checks the result. `reference/analysis.json` is the
unchanged accepted analysis. `reference/validation.json` is its **historical** Gate;
the current replay is a separate portability check and does not rerun that registered
source audit. `figures/` holds two existing figures rather than requiring a plotting
dependency. The workflow in `reference/python_workflow.md` explains how to supply
new corpora, detectors and attacks in the full project; those model workflows need
their optional dependencies and new scoring, and are outside this offline bundle.

These examples concern one essay task. Fixed native detector thresholds are retained;
AUROC and fixed-threshold accuracy answer different questions. Human sample size is
30, so zero observed false positives is uncertain. Rewrites are quality-limited
controls, with failed fidelity checks retained in the project. Unchanged/weak edits
cannot demonstrate resistance to a strong humanizer. See `reference/report.md` and
the provenance and third-party notices in `SOURCE_NOTICE.md`.

For the first independent user, follow `TRYOUT.md` and keep a record of the attempt
before opening the reference results. An automatic pass alone is not human feedback.
