# P1: corpus validity and saved-row mechanism audit

## Evidence and validation

The original P0 experiment was replayed once because it predates row-level archives.
The replay reproduces its configuration, corpus hash, point metrics and bootstrap
intervals. The score archive contains 12,000 rows: 2,000 examples × two detectors ×
three conditions. A separate archive contains the 2,000 AI-text rewrites, saved before
detector evaluation. Human texts and their detector scores are unchanged by both attacks.

Sources:

- Original: `results/hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-0736.json`.
- Replay and archive manifests: `results/hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-2050.json`.
- All statistics below: `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`.
- Judgment and next-corpus protocol: `results/hf-mixed_length+mechanisms_decision_20261117-2055.json`.

The files under `results/` are the numerical authority. Analyses read saved text and
scores; they neither regenerate attacks nor rerun detectors.

## Length distributions and held-out classification

The original sample is the first 1,000 nonblank train examples from each corpus.
Whitespace-delimited word count is the primary feature; Unicode character count is a
sensitivity analysis. Quartiles use linear interpolation at `(n - 1) p` (type 7).

| Length | Class/source | Q1 | Median | Q3 |
|---|---|---:|---:|---:|
| Words | AI / Alpaca | 8 | 23 | 66 |
| Words | Human / AG News | 27 | 38 | 47 |
| Characters | AI / Alpaca | 44 | 145.5 | 416 |
| Characters | Human / AG News | 166 | 242 | 290.25 |

Source: `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`,
`length_distributions`. Each class has 1,000 observations.

Exact word-count overlap is 0.359; overlap after fixed ten-word binning is 0.389.
The word-count KS distance is 0.425. Character-count overlap is 0.269 exactly and
0.367 in fifty-character bins; its KS distance is 0.445. Overlap is
`sum_length min(p_AI, p_human)`, with 1 indicating identical empirical distributions.
The full bin edges and counts are in the same result file.

Two model forms were fixed before evaluation: a training-optimal decision stump and
a histogram classifier whose ten quantile bins are fitted on training rows only.
Both use the same seeded, stratified five-fold split. The histogram can detect a class
concentrated at both short and long lengths. Held-out scores, predictions and fold IDs
are retained in the `.analysis.jsonl` sidecar.

| Single feature | Model | Out-of-fold accuracy [95% CI] | AUC | FPR | Abstention |
|---|---|---:|---:|---:|---:|
| Words | Stump | 0.7125 [0.6925, 0.7320] | 0.7018 | 0.029 | 0 |
| Words | Histogram | 0.7940 [0.7770, 0.8115] | 0.8500 | 0.160 | 0 |
| Characters | Stump | 0.7225 [0.7025, 0.7420] | 0.7124 | 0.019 | 0 |
| Characters | Histogram | 0.7930 [0.7745, 0.8100] | 0.8581 | 0.119 | 0 |

Source: `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`,
`length_classifiers`. These corpus-label probes always make a class decision; a tied
training frequency goes to the human class. Their frequency scores are distinct from
the benchmark detectors' reserved abstention value. Bootstrap intervals condition on
the saved held-out predictions and do not include model-refitting uncertainty.

For comparison, the unchanged P0 perplexity detector has accuracy 0.7160, AUC 0.805739,
FPR 0.083 and abstention 0.069. The word-histogram accuracy advantage is 0.0780,
with paired-bootstrap 95% CI [0.0530, 0.1080]. This is substantial corpus-label leakage
from length alone, and the raw P0 pairing will not serve as the main benchmark.

This finding does not establish that all perplexity separation is a length artifact.
An exact-word-count matched subset retains 359 examples per class (35.9% coverage).
Its word-only probes have accuracy and AUC 0.5, while perplexity has accuracy
0.8245, AUC 0.9101, FPR 0.0975 and abstention 0.00139. The target population changes
under matching, so these are conditional descriptive measurements, not a causal
full-versus-matched effect. Genre and topic remain uncontrolled.

Within-class Spearman correlations between word count and perplexity score are 0.6634
for AI and 0.4682 for human texts. The result file also reports length-stratified
metrics, including strata without both classes; their AUC is explicitly undefined.
Short AI answers are an important part of this sample's detector failure, which a
single pooled accuracy obscures.

## What actually changed after attacks

Let A mean an AI prediction, U the detector's exact neutral score, and H a judged
human prediction. Threshold remains strictly `score > 0.5`; U stays in denominators.
The following counts refer to the 1,000 AI examples. Human decisions are unchanged.

| Detector × attack | Correct → U | Correct → judged wrong | Wrong → correct | Net lost correct | Newly U |
|---|---:|---:|---:|---:|---:|
| Heuristic × sentence merge | 65 | 69 | 75 | 59 | 84 |
| Perplexity × sentence merge | 0 | 39 | 0 | 39 | 0 |
| Perplexity × noise | 0 | 492 | 0 | 492 | 0 |

Source: `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`,
`mechanisms`. Full 3×3 transition tables and the affected row IDs are saved.

The heuristic's 84 new abstentions include 65 previously correct and 19 already
incorrect decisions. All 84 trigger its fewer-than-two-sentences guard; none trigger
the fewer-than-five-English-words guard. Signal removal is therefore observed.
It explains only part of the change: 69 additional errors occur among judged texts,
while 75 old errors become correct. The net loss is `65 + 69 - 75 = 59`, rather than
an exclusive transition into abstention. The proposed heuristic mechanism needs this
mixed-mechanism qualification.

Perplexity preserves exactly the same 138 abstaining AI row IDs under both attacks.
There are no entries to or exits from abstention. Sentence merge creates 39 new false
negatives and noise creates 492, all among judged texts, without offsetting corrections.
Thus the proposed operational distinction holds for perplexity. Describing this as
linguistic signal pollution remains an interpretation; transition accounting alone
does not establish a causal linguistic mechanism.

## Corpus decision and remaining scope

The decision file fixes the repair protocol before its execution: use all available
train rows as the candidate pool and select 2,000 examples per class without replacement,
with seed 0, by exact joint matching on whitespace word count and character count.
Keep matched pairs together in held-out folds. Save the fixed selected text, source,
candidate row ID, pair ID and hashes for reuse in P2 and P3. Validate both observed
length features on the resulting corpus before continuing.

Matching two length measures retains the instruction-response versus news genre gap,
and does not control tokenization or topic. Equal-length pairs are sampling controls,
not semantically matched human/AI versions of the same document. These limits remain
part of any later C1 claim.

### Frozen corpus validation

The repair completed successfully. Source:
`results/hf-matched_length_none_20261117-2100.json`; independent archive/load checks:
`results/hf-matched_validation_none_20261117-2101.json`.

The full candidate pool contains 51,974 nonblank AI and 120,000 human texts, with
15,406 available joint-length pairs. The frozen selection contains 2,000 examples per
class. Both classes have word-count Q1/median/Q3 of 27/40/53 and character-count
Q1/median/Q3 of 165/243/322. Their complete empirical distributions match exactly
for both features: overlap 1 and KS distance 0. The two held-out length probes each
have accuracy and AUC 0.5 for both features. These are construction checks of the
control, rather than independent authorship evidence.

All 4,000 candidate row IDs and all 4,000 selected text strings are distinct. There
are no exact-text duplicates within either label, across labels, or across stored folds.
All 2,000 pairs contain one row per label, have identical joint lengths and stay in
the same fold. File and text hashes, repeatable loading and full class counts pass.

`scripts/configs/p1_matched.json` points to this immutable local archive by SHA256.
The configuration was resolved and all 4,000 examples loaded successfully. Detectors
have not yet been evaluated on this new full corpus; the earlier 0.9101 perplexity AUC
belongs to the 359-per-class P0 subset, not to this new selection.

P1 is complete. P2's paper-definition check awaits permission to obtain the original
Fast-DetectGPT paper and author implementation: the standing network constraint permits
only corpus and model downloads, and neither reference is present locally. No P2
detector has been presented as a validated reproduction or evaluated for its gate.

## Noise's role in the paper

Noise deliberately deletes or duplicates characters and changes case. Its measured
perplexity accuracy drop of 0.246 is retained as a destructive sensitivity control.
It supplies limited evidence about a practical humanizer expected to return readable
text. C1's practical robustness claim needs the P3 back-translation and synonym attacks,
with their readability and meaning checked. The original corpus's length confound is
an additional limitation on that P0 number.
