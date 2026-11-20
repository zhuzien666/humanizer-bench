# Two-task text-only essay demonstration: development generation protocol v1

Fixed before outputs, 2026-11-19 local date. The maintainer selected a text-only
task subset and full-text chunk scoring on 2026-11-19. Prior studies and failures
remain unchanged. This is a small JOSS software application, not a general test
of authorship validity, demographic fairness or generator superiority.

## Population and separation

Use the fixed ASAP 2.0 author release 060ab225ca0984c0bf43ff222bf6bb2bc6195b6f.
Only two tasks have been approved through the current text-material audit:
23337 (Electoral College) and 23349 (Car-Free Cities). Complete material is taken
from their respective PDF source pages, excluding the final writing-task/UI page.
The final-page instruction words match the corpus assignment words exactly.
Shared text includes source attributions and footnotes; no OCR or summary is used.
The original test UI and elapsed writing time are not reproduced. Source articles
may be in model pretraining; essay collection year and author isolation are not
established. Publisher-labelled student essays are the human reference.

Hash ordering of `essay-demo-v1\0asap2:<task ID>` assigns 23337 to development
and 23349 to test. Do not pool them as independent replications of one genre:
the former requests an argumentative letter, the latter an explanatory essay.
The preparation manifest fixes 10 development and 30 test human essays, sampled
by seed/task/original-ID hash. Explicit missing assignments, PROPER_NAME markers,
blank text and exact duplicates are excluded before sampling; length and rating
are not filters. All original metadata and rejection counts are preserved.

The earlier 2-development/5-test-task proposal is replaced by 1/1. Consequently
the initial generation pilot is eight outputs (one development task, two models,
four independent seeds), rather than sixteen. The prospective main demonstration
has 30 human and 30 outputs per generator on one held-out task: 90 unique texts.
It supports conditional descriptions, not inference about task populations.

## Frozen development generation

`scripts/configs/essay_demo_pilot.json` pins model revisions, task hash and seeds.
Use local Qwen3-8B and Mistral-7B-Instruct-v0.3 MLX 4-bit weights sequentially,
temperature 0.7, top_p 0.9, seeds 0–3, no model/draft/cache sharing across requests.
The complete instruction and source passages appear in one user message, without
human answers. Qwen thinking is disabled through the tokenizer template option;
the same option is passed to Mistral's template. The actual templated prompt and
token IDs are archived. Input limit 8192 tokens, output ceiling 1536 including
terminal EOS; no truncation, cleanup, best-of selection, retry or rewording.

Before inference, verify all source/config/code hashes and tokenize the complete
development prompt for both pinned tokenizers. Preserve a separate source
registration with the source commit and file hashes. Each model process writes
one exclusive generation archive and a provenance-complete JSON summary. Every
completed row and any failing stream are retained before the process exits.
Do not run the second model after a technical failure in the first.

## Checks and interpretation

All eight outputs must be nonblank, have internally consistent token counts,
naturally terminate with EOS below the ceiling, and replay with valid hashes.
Technical failures stop the pilot and are diagnosed without automatically
retrying the same request or raising caps. Duplicate text is retained and
reported; it is not resampled to improve apparent diversity.

Review all eight outputs for the requested genre, position/counterclaim where
requested, use of multiple sources, unsupported claims and unwanted prefatory
material. These are AI-assisted assessments, not human annotation or a measured
fidelity certificate. Fresh composition is not a paraphrase of a human answer.
Report the observations before deciding readiness. Poor scores or absent
differences are not technical failures, and no detector result selects a model,
prompt or output. No detector scoring is performed in this generation pilot.

## Full-text scoring policy, for the subsequent scoring protocol

Use named `*_fulltext_charmean` adaptations of the unchanged detector weights.
For each detector, construct contiguous, nonoverlapping character spans that
fit its own tokenizer's 512-token budget including special tokens, preferring
whitespace boundaries. Each span is scored without truncation. Archive offsets,
text, token counts and chunk scores. Every original character appears exactly
once; segmentation may differ by tokenizer while complete source text is shared.

The document score is the arithmetic mean weighted by character span length.
Neutral chunk scores remain in the mean; record the neutral character fraction.
All-neutral documents return exactly 0.5. A mean exactly 0.5 from judged chunks is
nudged one float below it, retaining the strict human tie-break without inventing
an abstention. These aggregate scores are not calibrated document probabilities.
Report native configuration and adaptation separately; transferring an existing
cutoff to this aggregation does not establish its calibration on essays.

The later scoring/matrix protocol must fix cutoffs, sampling uncertainty and
quality-limited attack handling before test scores. Pilot success does not
automatically register that later experiment or qualify the historical Qwen
humanizer. Preserve all archive-only reanalysis and existing local-only rules.
