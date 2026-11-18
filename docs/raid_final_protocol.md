# Final RAID transfer protocol: four quality-limited controls

This document fixes the RAID transfer analysis before any RAID detector or
attack inference. It supersedes the prospective cohort/attack/inference wording
in `docs/raid_protocol_draft.md`; that draft and all earlier artifacts remain
unchanged. The maintainer authorized completion of the four remaining controls
after the main MT attempt failed technical validation. RAID inference may begin
only after the registered four-control main P3 experiment passes its Gate.

## Authority and bindings before inference

Inherit the detector and attack definitions, source pins, score conventions and
quality limitations of `docs/p3_four_control_protocol.md` and the frozen main
registration `results/hf-matched_none_four-control-registration_20261118-0609.json`
(SHA256 `e904aa34ca2d35d3dee5866e22dee028d6edd4a93dbb122766e7ea2889482a77`).
Its configuration is `scripts/configs/p3_four_controls.json`, SHA256
`0001bdfd61a68867f6a1a046fefd01c6c389465b7aa9b8cb65db1bb32583fc78`.
These inherited bytes fix the four controls independently of their detector
effects. RAID changes the saved population and bootstrap blocks, not their
parameters or the detector thresholds.

The RAID-specific configuration is `scripts/configs/raid_four_controls.json`,
SHA256 `a9bbea85e0805d333f8b48a338ac9aafded2033c35e076804eb27a520a4c8474`.
Its detector/attack specifications are byte-structurally identical to the main
configuration; only the dataset name/path/hash changes. The formal execution
registration is still pending the passed main Gate and dataset-name adapter.
Before any inference, save and freeze that registration with the exact corpus and manifest
hashes below, this protocol's hash, the main registration/configuration hashes,
the passed main P3 Gate artifact, the P2 calibration reference, all model/resource
and producer-source hashes, software versions, seeds, limits, and the analysis
settings below. A pending binding is not permission to infer from an approximate
configuration. Record the actual source commit and UTC registration time. Verify
the frozen inputs again before execution; do not overwrite historical records.

## Immutable population and source scope

Use only `results/raid_source-paired_none_20261118-0549.corpus.jsonl`, SHA256
`849a1e566a7355773d2aeb4e8116c5f299ec540f51cde62298ecf23877fd8071`,
with its completed manifest
`results/raid_source-paired_none_20261118-0549.json`, SHA256
`5073b3fd003701de9f7a34b39c9a0f4c811caa09f22162a3547b1fce1be44b92`.
It contains 1,000 fixed texts: 500 human/AI source pairs, 250 news pairs and
250 reviews pairs. Each saved pair/fold contains both labels. The AI condition
is the publisher's literal `gpt3`, `sampling`, repetition penalty `no`, attack
`none` condition from its labeled clean train release.

The manifest records the completed publisher CSV census, joins, candidate pool,
global seed-0 source-hash ranking, exact-text uniqueness and exclusions against
P1, P2 development and numerical-validation texts. This protocol does not select
the cohort again. The downloaded CSV has 801,662,741 bytes and SHA256
`c5467bca6fc7f5c728c676450c7f84ce401df6c6ccc6d82c47e3b5f3c6d6fce4`;
its retrieval record is `results/raid_none_source-download_20261118-0538.json`.
Its actual bytes are identified independently of the separately archived
Hugging Face revisions. Retain original UUIDs and attribution. Unresolved
README/paper differences concerning the `gpt3` backend and news source stay
unresolved; report the literal release tags rather than an inferred backend.

Verify `AI.source_id == human.id`, self/source and generation IDs, title/domain
agreement, one human and one AI row per saved pair, all text hashes and the exact
250-pair domain allocations. Source linkage controls title/domain generation
context; it does not imply semantic equivalence, matched length or authorship.
There are 499 distinct `(domain, title)` combinations: two news source pairs
share one title. Exact-text uniqueness does not establish independent topics or
authors. Do not call these 500 independent prompts; source-pair intervals do not
model dependence between the two distinct source IDs sharing a title.

## Observed length limitations retained

The completed length-only audit is
`results/raid_source-paired_length_none_20261118-0603.json`, SHA256
`dadab5706a7789c3e0725da3aa92694876429f2675cc0c8222604389eede9ff2`.
Its five-fold classifiers keep source-pair members together. Pooled word-count
stump accuracy is 0.776, with fixed-OOF-prediction 95% interval [0.753, 0.800];
the word histogram AUROC is 0.844782. This is substantial residual class-length
separation, not a causal attribution of eventual detector behavior. Retain the
audit's word/character distributions, overlap, KS and domain-specific probes;
their intervals omit refitting uncertainty.

The tokenizer-only audit
`results/raid_source-paired_tokenizers_none_20261118-0551.json`, SHA256
`bf14fdbd9130d0003077599eaad81ec552462e4d28a9b6751a34cadb8116754e`,
finds 168/500 human clean texts above the fixed GPT2 512-token scoring cap,
versus 0/500 AI texts. The 512-token cap therefore exposes different fractions
of the two classes' complete texts to the likelihood-based detectors. Report
actual clean/attacked detector-input lengths and cap flags alongside this
pre-inference finding. The source corpus is not cropped, repaired, length
matched, re-paired or reselected to remove this limitation.

## Frozen systems and four controls

Use the same heuristic, perplexity and analytical Fast-DetectGPT implementation
as main P3. Both language-model methods use pinned
`distilbert/distilgpt2` revision `2290a62682d06624634c1f46a6ad5be0f47f38aa`,
their existing English-word/input guards and 512-token scoring limits. Fast
production moments remain float64 over CPU float32 model logits, with same-forward
author-float32 diagnostics. This is a small-surrogate variant, not the published
larger-model benchmark setting or access to RAID's source generator.

Keep the API threshold at 0.5, the strict `score > threshold` rule and the
reserved neutral score 0.5. Abstentions remain in accuracy/FPR denominators and
operational AUROC. The Fast raw cutoff is fixed at -0.3237347833091946 from
`results/hf-matched_fast_detect_gpt_clean_20261117-2155.json` (SHA256
`f690e9731974aeb883a174f089a935fcabb74c5df5d2e6ca7747416d42fb732b`).
There is no RAID threshold fit, sign reversal, probability calibration or
post-result detector selection.

Apply each control once to each of the 500 clean AI texts, independently from
the clean input; retain every identity and poor-quality output. Human texts are
unchanged. Share byte-identical rewrites across all three detectors:

| Control | Inherited fixed parameters | Interpretation limit |
| --- | --- | --- |
| `sentence_merge` | rate 1.0, seed 0 | Formatting intervention; its scope is not general humanization. |
| `noise` | rate 0.05, seed 0 | Destructive typo control, not realistic readable humanization. |
| `synonym` | rate 0.1, seed 0, the registered WordNet ZIP/hash and shared unique-synset rule | Low effective coverage and contextual fidelity are reported, not assumed. |
| `instruct_paraphrase` | registered Qwen model, exact messages/template, greedy non-thinking generation, seed 0 | Fluent outputs have documented content drift; not fidelity-qualified. |

Qwen model/tokenizer are `mlx-community/Qwen3-8B-4bit`, revision
`545dc4251c05440727734bcd94334791f6ab0192`. Preserve the exact main configuration's
system/user strings and chat-template behavior, full input cap 4,096 tokens and
**1,024-new-token** safety cap. No chunking, retry, candidate choice, content
cleanup, crop or prompt revision is introduced. The 1,024 bound was prospectively
fixed for both main P3 and RAID after tokenizer-only readiness measurements;
all other generation settings are unchanged. Earlier qualification outputs used
512 and ended naturally by 128 tokens. Preserve those old configurations and
failed quality decisions; the bound amendment does not requalify an attack or
guarantee successful termination on RAID. Strict blank/cap/EOS/input-preservation
validation remains required and any technical failure is recorded and stops
execution for review, without automatic limit increases or sample deletion.

MT is not a fifth completed arm. Preserve the failed five-condition main attempt
and `results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json` separately:
the short Markdown-table input produced punctuation repetition and reached the
strict MT limit before any detector scores. No MT accuracy, drop or confidence
interval is imputed, and no further MT repair/retry is part of this protocol.

## Archive checks and numerical sensitivity

Expected complete RAID dimensions are 1,000 rows, 500 source pairs, three
detectors, four attacks, 12 matrix cells, 15,000 score records
(`1000 * 3 * (1 + 4)`) and 2,000 AI rewrites (`500 * 4`). Save raw clean/attacked
texts, row/pair/domain/source identities, hashes, scores, predictions, neutral
flags and all available model/generation details to complete JSONL archives.
Use physical-LF JSONL parsing; source-internal Unicode line separators are text.
Retain source/configuration/model/runtime pins and input/output SHA256 bindings
in every self-describing result and analysis. Log failed runs and valid partial
archives under `results/`; terminal-only numbers are not evidence.

Verify completeness, one-to-one identities and shared rewrites, human invariance
across conditions, source-pair/domain structure and reconstruction of all point
metrics before interpreting intervals. Archive validation failures stop progress.
An analyzer status `completed` alone is not an independently passed Gate.

Retain the production Fast cutoff and same-forward float32 diagnostics for every
condition. The sensitivity cutoff learned from P2 development in float32 remains
-0.3235195726156235; it is diagnostic only. Do not fit a new cutoff on RAID or
attacked texts. Share genuine production abstentions, explicitly flag missing or
invalid float32 rows, and do not silently drop them into a counterfactual Gate.
Report exact prediction flips and AUROC differences at the frozen cutoffs, with
the inherited materiality/review policy. An unresolved numerical review flag
requires explicit review before interpretation, not automatic retuning.

## Estimands and paired uncertainty

For every detector/control, report pooled and news/reviews clean/attacked
accuracy, FPR, abstention, operational AUROC and accuracy drop
`clean_accuracy - attacked_accuracy`. Operational AUROC and domain-specific
contrasts are descriptive. Report effective rewrite coverage and state
transitions; automated edit/number/negation flags are not proof of semantic
preservation. The pre-existing quality failures and AI-review limitations remain
visible even if a detector effect is large.

The primary sampling unit is a saved source pair. For each bootstrap draw,
independently sample 250 news pair IDs and 250 reviews pair IDs with replacement
within their domains. Preserve both labels and all aligned detector/condition
observations whenever a pair is selected. Use seed 0. This retains the observed
equal domain mixture and pair dependence; it differs from the main study's
artificial equal-length blocks.

Cell intervals and direct clean-minus-attacked drop intervals use 1,000 paired
block resamples. Every drop uses `bootstrap_ci_diff` with the domain strata and
an accuracy metric that flattens whole human/AI blocks. Never subtract marginal
confidence limits. News/reviews cell and drop intervals use their own 250-pair
blocks, 1,000 draws and seed 0.

The primary transfer family is all 12 pooled detector-pair drop contrasts:
`choose(3, 2) * 4`, with contrast `drop(A) - drop(B)`. Positive values mean A
loses more accuracy. Use paired per-source-pair loss differences, the same
within-domain resampling, 20,000 draws and seed 0. Report pointwise 95% and
Bonferroni simultaneous-family 95% percentile intervals, using per-contrast
confidence `1 - 0.05 / 12`. This is a separate family from main P3, not an
unannounced pooled 24-test analysis. Domain-specific contrast estimates are
points only; do not make domain-interaction or domain-specific significance
claims, or expand the inferential family after seeing them. A significant cell
and nonsignificant cell do not by themselves establish an interaction.

Intervals condition on this selected release/cohort, archived transformations,
fixed models and prior calibration. They do not include calibration, training,
fold-refitting or quality-review uncertainty. The repeated-title caveat remains.

## Decision and paper scope

Preserve poor transfer, neutral-heavy behavior, ineffective rewrites and quality
failures. Do not select a replacement cohort, generator, domain, control or
cutoff because of the measured results. Distinguish technical completion,
archive/Gate validation and scientific interpretation. Numerical validation
failures stop; judgment calls require recorded reasons and evidence rather than
changes to observations.

This is a small transfer stress test of fixed algorithms under four openly
quality-limited interventions, one literal generator condition and two English
domains. It is not an official RAID leaderboard result, a general detector
ranking, a fidelity-qualified humanizer robustness test, or evidence that style
alone causes detector failure. Source linkage, residual length separation,
differential scoring truncation, transformation content/coverage differences,
shared surrogate model family and AI-assisted quality judgments constrain every
claim. Main/transfer numerical agreement would be conditional replication, not
proof over all RAID generators, domains or realistic humanizers.
