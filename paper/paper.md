# A local audit of AI-text detector evaluation: length, abstention, and transformation quality

## Abstract

We audit corpus design, transformations and decision conventions for three local
AI-text detectors. In an initial Alpaca/AG News sample, a word-length-only probe
reaches 0.794 accuracy, exceeding the fixed perplexity detector's 0.716
(abstention 0.069). We
therefore evaluate a separate population of 2,000 texts per class jointly matched
on word and character counts. Sentence merging reduces heuristic accuracy by
7.25 percentage points, but also reduces perplexity and Fast-DetectGPT by 3.725
and 2.55 points. A fixed Qwen rewrite costs the likelihood methods 8.65 and 6.10
points. No readable transformation passes the fidelity screen, so these are
quality-limited stress conditions. A 500-source-pair RAID transfer check retains
the settings: perplexity has 0.93848 AUROC yet a 0.63 false-positive rate, with
0.001 abstention. Only three of its twelve familywise detector-drop contrasts
exclude zero, all under destructive noise. Separately, a current JFLEG audit
finds 298/300 neutral heuristic outputs; changing how equality is classified
moves the false-positive rate from zero to 0.9933 without changing abstention.
Full rewrites and individual scores support archive-only reassessment. The
measurements support conditional algorithm-by-intervention differences and
identify limits on threshold transfer, semantic fidelity and authorship claims.

## 1. Introduction

AI-text detector evaluation depends on corpus labels, text transformations,
score interpretation and uncertainty estimates. Length differences can separate
collections, edits can change content as well as style, and threshold conventions
can turn neutral scores into accusations. An accuracy figure alone cannot
establish the authorship capability a reader might infer.

False accusations can penalize human writers, while missed machine text defeats
the intended screening policy. Evaluating both errors requires relevant human
and machine populations, explicit decision rules and transformations whose
quality is measured separately from their detector scores.

Liang et al. (2023) documented false accusations on non-native English essays
among the public detectors they evaluated, and found that lexical rewriting
changed decisions. This motivates examining both writing populations and edits.
Our learner/correction comparison concerns one corpus and detector at sentence
level, so it is a separate, narrower study.

We audit these choices in a small, fully local benchmark containing a
sentence-length-variation heuristic, a perplexity score and an analytical
Fast-DetectGPT variant using one small pretrained language model. This
evaluation concerns these implementations. Commercial systems and general
detection performance remain outside its scope.

We ask how much separation length supplies in an initial human/machine corpus,
what remains after controlling it, how specified transformations affect the
detectors, and how a no-evidence state affects reported false positives. A
source-linked RAID transfer check tests dependence on the population. A
historical matched learner/correction study provides separately scoped evidence
on human-only false positives.

Several translation and lexical candidates failed score-blind fidelity or
coverage checks. A stronger instruction model produced fluent outputs but failed
a held-out supplementary screen. A registered main attempt then stopped when a
short table caused translation to repeat punctuation. These retained failures
make the completed-control study a quality-limited stress test, unable to
establish robustness to strictly equivalent humanization.

The audit combines length controls, complete score/rewrite archives, paired
comparisons and explicit abstention reporting. Observed accuracy changes alone
cannot establish their causal mechanisms.

## 2. Design and methods

### 2.1 Operational definitions and archived evidence

Each example has text, a binary corpus-provided label and a source tag. Attacks
start from clean machine-labelled text; human examples remain unchanged. All
detectors receive byte-identical rewrites within each condition. Scores above
0.5 are classified as machine text. Equality to 0.5 is reserved for no evidence
and classified as human. Scores are not calibrated authorship probabilities.

Accuracy and false-positive rate retain abstentions in their denominators. We
report abstention beside both so that inability to judge remains visible.
Operational AUROC includes neutral scores and is descriptive. Class-state
transitions distinguish an incorrect active decision from a neutral response;
they do not by themselves identify a causal signal in the text.

Every experiment records configuration, actual sample size, model/resource pins,
library versions, seed, threshold, UTC times, duration and source commit.
SHA256-bound JSONL sidecars retain complete clean/attacked texts, labels, sources,
identities, scores, decisions, neutral flags and diagnostics; failed runs retain
valid partial records. These support later analysis without repeating inference.
The evidence index lists artifact identifiers and JSON locations.

Four small interfaces separate repeatable example iteration, seeded text
transformation, detector scoring and metric calculation. The research runner
constructs configured components through the Python API. It applies each
transformation once to the machine class, shares the resulting strings across
detectors, and saves clean scores once per detector. This arrangement makes
comparisons use identical inputs and permits new analyses of the saved scores
without regenerating text.

### 2.2 Length control and the evaluation population

The initial balanced sample contains 1,000 Alpaca responses and 1,000 AG News
texts. These are different collections with corpus-provided class assignments,
not matched authors or prompts. We audit whitespace-word count and Unicode
character count using quartiles, empirical overlap and KS distance. Five-fold
held-out decision-stump and histogram classifiers use only length. Histogram
boundaries and class frequencies are fitted within each training fold. Their
class-score ties do not have the detector's no-evidence semantics.

The replacement population selects 2,000 pairs without replacement from the full
available collections, jointly matching word and character counts. Each pair
contains one human and one machine example and stays together in diagnostic
folds. A separate 400-pair development set excludes test candidate IDs and exact
texts. Matching leaves genre, topic, format, prompt and semantic differences
uncontrolled, and common-support selection changes the evaluation population.
Sources: P1A, P1M and P2.

### 2.3 Detectors and fixed calibration

The heuristic maps the coefficient of variation of regex sentence lengths
through a fixed logistic transform. It returns neutral when there are fewer than
two usable sentences or too few words. It is a simple baseline with fixed priors.
The perplexity detector maps average next-token likelihood from distilgpt2
through its existing fixed transform; higher perplexity lowers its machine score.
Both algorithms retain their existing decision thresholds.

DetectGPT (Mitchell et al., 2023) compares a passage's log probability with those
of perturbed passages to estimate a local curvature statistic. The
Fast-DetectGPT variant follows Bao et al.'s (2024) analytical conditional
discrepancy: the summed deviation of observed next-token log probabilities from
their conditional expectations, standardized by the square root of summed
conditional variance. Scoring and reference distributions use the same pinned
distilgpt2 surrogate. This differs from the paper's larger-model benchmark
configuration and provides no white-box access to the corpus generator. Both
likelihood methods share a pretrained model family despite different statistics.

A single raw cutoff, −0.3237347833091946, is fitted on the independent development
data and frozen before test scoring. Production conditional moments use float64;
same-forward float32 diagnostics quantify numerical sensitivity without
recalibrating on attacks or RAID. Formula validation compares both implementations
at equal precision on captured logits. The earlier failed cross-precision check
is preserved separately. Model/tokenizer and implementation identities are in P2
and its numerical-validation artifacts.

### 2.4 Transformation quality and the four-control amendment

The final controls are sentence merging (rate 1), character noise (rate 0.05),
conservative shared-synset WordNet substitution (rate 0.1), and one fixed local
Qwen3-8B 4-bit copy-editing configuration. Seeds are zero. Qwen uses a pinned
tokenizer, non-thinking template and greedy decoding, with complete passage input
and no repair or candidate selection. A tokenizer-only RAID audit prompted a
prospective safety-ceiling increase from 512 to 1024 for both main populations.
Earlier qualification outputs ended naturally by 128 tokens; their quality
failures under the 512-token configuration remain unchanged. Scoring limits and
detector cutoffs are unchanged.

The quality programme first used 32 development examples across length quartiles,
then a frozen disjoint 64-example confirmation group. Two AI-assisted reviewers
read source/output pairs and retained separate judgments. The revised
supplementary rubric distinguishes strict preservation (D0), limited peripheral
drift with positive core-content checks (D1), material change (D2), and
uncertainty (DU). Its eligibility screen requires at least 58/64 jointly
core-retained and not degraded according to both reviewers, 61/64 not degraded,
22 effective rewrites, and zero severe new errors. This revision was authorized
and frozen before confirmation outputs. It does not erase the original strict
exploration failure. These judgments are not blinded human annotations or
population fidelity estimates.

An original pinned Marian round-trip translation control was included in the
first main registration. It failed strict output validation before detector
scoring. The maintainer then authorized a new four-control registration removing
only MT; no detector effect was available for arm selection. The failed attempt,
its partial transformations and all earlier quality studies remain evidence.
Noise is a destructive control, WordNet can have little effective coverage, and
Qwen has documented semantic drift. Attack strengths and fidelity are not
equated by their nominal parameter values. Sources: Q64, MTF and REG4.

### 2.5 Paired comparisons and transfer

Define accuracy drop as clean minus attacked accuracy. Its direct detector
contrast is drop(A) − drop(B), positive when A loses more accuracy. Both
populations have balanced classes and unchanged human predictions, so accuracy
drop is half the decline in machine-text recall. The
main-study family contains all three detector pairs across four controls:
12 contrasts. Cell intervals use 1,000 resamples; direct contrasts use 20,000,
seed 0, with pointwise 95% and Bonferroni familywise 95% percentile intervals.
Every drop is computed with paired `bootstrap_ci_diff`; marginal intervals are
not subtracted. Main-study resampling retains complete saved length pairs and all
aligned conditions. A significant cell beside a nonsignificant cell is not a
detector interaction test.

The RAID transfer population contains 500 distinct source-ID pairs, 250 each from
news and reviews, under the publisher's clean `gpt3`/sampling/no-penalty label.
The complete publisher CSV is content-hashed independently of the Hugging Face
revision. AI `source_id` is joined to the human document ID, with title/domain
consistency checks. Selection uses a fixed hash ranking, global exact-text
uniqueness and exclusions against prior populations/probes. These generations
are title/domain-linked, not semantic rewrites of their human counterpart.
There are 499 distinct title/domain combinations, so the 500 source IDs should
not be described as 500 independent prompts.

RAID keeps the frozen detectors, cutoff and four controls. It resamples source
pairs independently within each domain, retaining both labels and all conditions.
Its 12 pooled direct contrasts form a separate family; domain cell/drop intervals
are secondary and domain contrast points descriptive. Significance in either
study alone is not treated as a joint confirmation. Bootstrap intervals condition
on the archived samples, fixed models, transformations and calibration; they do
not include retraining or calibration uncertainty. Independent validation scripts bind
complete archives to the registrations and reconstruct point estimates and
transitions. CI checks verify the frozen implementation, paired method, draws,
family and interval structure, without claiming a second independent resampling
of every interval. Sources: RP and RL.

## 3. Results

### 3.1 Length separation and its control

On the initial sample, the word-only histogram classifier reaches 0.794
held-out accuracy, exceeding fixed perplexity by 0.078 (paired 95% interval about
[0.053, 0.108]). Human word-count Q1/median/Q3 are 27/38/47, versus 8/23/66
for machine text. Exact overlap is 0.359, fixed-bin overlap 0.389 and KS distance
0.425. This supported replacing the
population before new detector evaluation. It does not show that all perplexity
separation was caused by length: genre and topic also differ, and matching
changes which examples are evaluated. Source: P1A.

The selected matched population has identical class word quartiles 27/40/53 and
character quartiles 165/243/322. Both exact overlaps are 1 and KS distances zero;
the specified grouped length probes attain 0.5 accuracy and AUROC. This is a
construction check. It establishes neither class indistinguishability on other
features nor authorship validity. The clean Fast surrogate achieves 0.8715
accuracy (paired 95% CI [0.86075, 0.88125]) and 0.942924 AUROC; FPR is 0.148 and
abstention 0.0005. The remaining collection differences prevent attributing this
performance specifically to machine authorship. Sources: P1M and P2.

![Word-count empirical cumulative distributions for the original corpus, length-matched P1, and source-paired RAID.](/Users/zienzhu/Developer/humanizer-bench/paper/figures/word_count_ecdf_20261118-062149-105583.png)

*Figure 1. Word-count empirical CDFs on a log horizontal scale. P1's class curves
coincide by construction; source-linked RAID retains a substantial class length
difference. Sources: archived original-corpus clean rows, P1M and RP. Exact input
hashes and rendering settings: `results/paper_figures_20261118-062149-105583.json`.*

### 3.2 Fluent rewriting does not establish fidelity

The original narrow synonym pilot changes none of 32 texts. Broader lexical and
translation candidates introduce wrong-sense substitutions or other meaning
errors; their records are retained rather than selected according to detector
outcomes. In the revised Qwen confirmation, the two reviewers find 45 and 41
strictly preserved outputs, respectively. Their conservative core-preserved/
nondegraded intersection is 45/64, below 58. Both find one severe beneficiary-role
change. Readability does not degrade on 64/64, and 61 outputs meet the rubric's
effective lexical-change criterion. Even accepting every eligibility dispute yields only 50/64. Source:
Q64.

Examples include strengthening should to must, weakening real-time to up-to-date,
and changing prices in your favour to prices to their advantage. These matter
for requests, conditions or participant roles. Fluent writing cannot exclude
content-mediated changes in detector scores. AI-assisted rubric agreement is
also not a substitute for independent human quality validation.

The five-condition main attempt then stops on the 15th AI input: a 69-token
Markdown price table. Marian forward decoding produces one comma and 508 hyphens
at the 512-token limit, with possibly forced EOS. The attempt lasts 12.567 seconds;
merge and noise each complete 2,000 rewrites, MT 14, and detector score rows are
zero. No larger-cap MT retry is performed. This is a reported technical failure,
with no fabricated MT accuracy or interval. Source: MTF.

### 3.3 Four-control stress matrix

The registered four-control run completes with 60,000 scores and 8,000
rewrites, and passes independent checks of its archives and point estimates. The original
five-condition attempt and fidelity qualification remain failed. Tables 1 and 2
report all 12 cells; human-input invariance fixes each detector's attacked FPR
to its clean value. All cell intervals retain complete length pairs.

| Detector | Clean accuracy [95% CI] | FPR [95% CI] | Abstention [95% CI] | AUROC |
| --- | --- | --- | --- | --- |
| Heuristic | 0.62475 [0.61225, 0.63750] | 0.17550 [0.16000, 0.19250] | 0.38000 [0.36300, 0.39700] | 0.60785 |
| Perplexity | 0.82850 [0.81750, 0.83975] | 0.08800 [0.07600, 0.09950] | 0.00050 [0.00000, 0.00125] | 0.91990 |
| Fast | 0.87150 [0.86075, 0.88125] | 0.14800 [0.13200, 0.16450] | 0.00050 [0.00000, 0.00125] | 0.94292 |

| Detector | Control | Attacked accuracy [95% CI] | Drop [paired 95% CI] | Attacked abstention [95% CI] | AUROC |
| --- | --- | --- | --- | --- | --- |
| Heuristic | Merge | 0.55225 [0.54050, 0.56500] | 0.07250 [0.05950, 0.08575] | 0.50425 [0.48750, 0.52150] | 0.61169 |
| Heuristic | Noise | 0.62500 [0.61250, 0.63775] | -0.00025 [-0.00075, 0.00000] | 0.38000 [0.36300, 0.39700] | 0.60819 |
| Heuristic | Synonym | 0.62475 [0.61225, 0.63750] | 0.00000 [0.00000, 0.00000] | 0.38000 [0.36300, 0.39700] | 0.60785 |
| Heuristic | Qwen | 0.63000 [0.61750, 0.64250] | -0.00525 [-0.01050, 0.00025] | 0.37975 [0.36275, 0.39650] | 0.61561 |
| Perplexity | Merge | 0.79125 [0.77900, 0.80325] | 0.03725 [0.03150, 0.04350] | 0.00050 [0.00000, 0.00125] | 0.89850 |
| Perplexity | Noise | 0.46700 [0.46025, 0.47425] | 0.36150 [0.35225, 0.37075] | 0.00050 [0.00000, 0.00125] | 0.16061 |
| Perplexity | Synonym | 0.82500 [0.81375, 0.83575] | 0.00350 [0.00175, 0.00550] | 0.00050 [0.00000, 0.00125] | 0.91748 |
| Perplexity | Qwen | 0.74200 [0.72950, 0.75400] | 0.08650 [0.07725, 0.09650] | 0.00050 [0.00000, 0.00125] | 0.87024 |
| Fast | Merge | 0.84600 [0.83425, 0.85675] | 0.02550 [0.02075, 0.03075] | 0.00050 [0.00000, 0.00125] | 0.92401 |
| Fast | Noise | 0.44800 [0.43925, 0.45650] | 0.42350 [0.41525, 0.43100] | 0.00050 [0.00000, 0.00125] | 0.27776 |
| Fast | Synonym | 0.86850 [0.85750, 0.87875] | 0.00300 [0.00125, 0.00500] | 0.00050 [0.00000, 0.00125] | 0.94075 |
| Fast | Qwen | 0.81050 [0.79875, 0.82250] | 0.06100 [0.05250, 0.06925] | 0.00050 [0.00000, 0.00125] | 0.89440 |


*Tables 1 and 2. Fractions, with 1,000-draw paired-block 95% intervals; AUROC is
descriptive. Source:
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json`,
`matrix`. Validation record:
`results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json`.*

Merging costs the heuristic 7.25 percentage points, versus 3.725 for perplexity
and 2.55 for Fast. The heuristic-minus-perplexity drop contrast is 3.525 points
(familywise interval [1.45, 5.65]); the heuristic-minus-Fast contrast is 4.7
[2.7, 6.75]. Structural editing therefore also harms both likelihood methods.
Noise barely changes the heuristic but costs perplexity 36.15 points and Fast
42.35. This destructive control does not establish readable-humanizer evasion.

Qwen costs perplexity 8.65 points and Fast 6.10; their difference is 2.55
[0.85, 4.25]. The heuristic's point-estimated 0.525-percentage-point accuracy increase
has a cell interval including zero. Original synonym substitution changes only 133/2,000 texts;
its small drops cannot establish resistance to effective rewriting. String-change
coverage is 1,378/2,000 for merging, 1,995 for noise and 1,959 for Qwen. These
counts do not certify effective semantic paraphrases. Source: the same analyzed
file, `contrasts` and `rewrite_diagnostics`.

All 12 primary direct contrasts appear in [Supplementary Table S1](/Users/zienzhu/Developer/humanizer-bench/paper/supplement.md).
Eleven familywise intervals exclude zero. The exception is perplexity-minus-Fast
under synonym substitution: 0.0005, with familywise interval [-0.00275, 0.00375].
This unresolved difference does not establish equivalence.

The heuristic's merge losses are mixed: 537 newly missed AI texts comprise
401 new abstentions and 136 active human predictions; 247 newly correct texts
offset them, leaving 290 net losses. Another 96 previously incorrect texts enter
neutral, producing 497 additional abstentions. Perplexity instead loses 150
active decisions and gains one; Fast loses 107 and gains five. Their abstaining
ID sets are unchanged. This supports an operational distinction, not a causal
signal-removal/contamination explanation. Source: `matrix[].transitions`.

A separate tokenizer audit finds no input above 512 tokens in any of the 20,000
main row/condition observations, ruling out scoring-window truncation here.
The complete Fast numerical audit triggers no prespecified materiality flag:
at the production cutoff,
float32 changes one noise prediction (1/4,000); the fixed development32 cutoff
changes none. The largest absolute AUROC difference is 0.0000035; the
0.00025 accuracy difference is below the frozen 0.001 review threshold. The
production64 estimates remain primary. Sources: ST and
`precision_audit` in the analyzed main file.

### 3.4 Source-linked transfer and residual length differences

The fixed RAID cohort retains substantial length separation. Human word-count
Q1/median/Q3 are 209.75/313/461 versus 94/132.5/193 for machine text. Exact overlap
is 0.290, fixed-bin overlap 0.428 and KS distance 0.564. A word-only stump reaches
0.776 held-out accuracy (95% CI [0.753, 0.800]); the word histogram's AUROC is
0.844782. The histogram AUROC remains approximately 0.85 within each domain.
These intervals condition on fixed out-of-fold predictions and omit refitting
uncertainty. These fold-fitted length probes are auxiliary diagnostics;
the benchmark detectors receive no RAID calibration. Source: RL.

Under the scoring tokenizer, 168/500 human texts exceed 512 tokens, compared
with 0/500 machine texts. The scoring cap is retained and its imbalance reported.
The source link controls an aspect of context; it does not produce a length-
balanced detection population. We retain this cohort and finding without
threshold tuning or post-audit sample replacement. Sources: RP and RT.

A post-generation audit verifies both tokenizer backends on all 5,000
row/condition observations. Human truncation remains 168/500 in every condition;
machine truncation is zero for clean, merge and synonym, 26/500 for noise and
5/500 for Qwen. Across human texts the cap retains 80.52% of potential
next-token positions, weighted by the original number of positions. These are
input-visibility measures; detector guards still determine whether scoring is
valid. RAID likelihood results therefore concern asymmetric prefix visibility,
not a comparison in which every complete document is read. Source: RST.

The transfer run completes with 15,000 scores and 2,000 rewrites. Its automatic
Gate correctly stops at the prespecified precision-review flag. One unchanged
human review crosses both float32 diagnostic cutoffs in every condition: pooled
FPR changes 0.258 to 0.260 (abstention 0.001), and reviews-domain FPR 0.336 to
0.340 (abstention zero). Independent
archive checks find identical integer losses for all 6,000 pair/detector/control
combinations, proving identical inputs to all 12 primary contrast bootstraps.
An actual rerun of 36 pooled/domain drop intervals finds maximum endpoint
difference zero. A separately recorded adjudication retains registered
production64 after completing every remaining validation check. The original
failed Gate, precision flag and 0.001 review policy remain unchanged. Absolute
metrics and their intervals are not declared precision invariant. Sources: RR
and RV; this is retrospective reassessment, not automatic Gate passage.

| Detector | Clean accuracy [95% CI] | FPR [95% CI] | Abstention [95% CI] | AUROC |
| --- | --- | --- | --- | --- |
| Heuristic | 0.66500 [0.63900, 0.69000] | 0.19800 [0.16800, 0.23400] | 0.00400 [0.00100, 0.00800] | 0.69779 |
| Perplexity | 0.68000 [0.66000, 0.69900] | 0.63000 [0.59200, 0.67000] | 0.00100 [0.00000, 0.00300] | 0.93848 |
| Fast | 0.85800 [0.83800, 0.88000] | 0.25800 [0.21800, 0.29800] | 0.00100 [0.00000, 0.00300] | 0.97520 |

| Detector | Control | Attacked accuracy [95% CI] | Drop [paired 95% CI] | Attacked abstention [95% CI] | AUROC |
| --- | --- | --- | --- | --- | --- |
| Heuristic | Merge | 0.65100 [0.62200, 0.67600] | 0.01400 [-0.00700, 0.03700] | 0.00500 [0.00100, 0.01000] | 0.67320 |
| Heuristic | Noise | 0.66500 [0.63900, 0.69000] | 0.00000 [0.00000, 0.00000] | 0.00400 [0.00100, 0.00800] | 0.69739 |
| Heuristic | Synonym | 0.66500 [0.63900, 0.69000] | 0.00000 [0.00000, 0.00000] | 0.00400 [0.00100, 0.00800] | 0.69779 |
| Heuristic | Qwen | 0.66300 [0.63500, 0.68900] | 0.00200 [-0.01300, 0.01700] | 0.00400 [0.00100, 0.00800] | 0.70046 |
| Perplexity | Merge | 0.64800 [0.62700, 0.66900] | 0.03200 [0.02200, 0.04300] | 0.00100 [0.00000, 0.00300] | 0.83280 |
| Perplexity | Noise | 0.18700 [0.16900, 0.20600] | 0.49300 [0.48800, 0.49800] | 0.00100 [0.00000, 0.00300] | 0.01283 |
| Perplexity | Synonym | 0.67800 [0.65800, 0.69600] | 0.00200 [0.00000, 0.00500] | 0.00100 [0.00000, 0.00300] | 0.93512 |
| Perplexity | Qwen | 0.65100 [0.62900, 0.67100] | 0.02900 [0.01900, 0.04100] | 0.00100 [0.00000, 0.00300] | 0.83203 |
| Fast | Merge | 0.81800 [0.79600, 0.84200] | 0.04000 [0.02900, 0.05200] | 0.00100 [0.00000, 0.00300] | 0.91396 |
| Fast | Noise | 0.40500 [0.38300, 0.42800] | 0.45300 [0.44100, 0.46600] | 0.00100 [0.00000, 0.00300] | 0.17200 |
| Fast | Synonym | 0.85500 [0.83500, 0.87700] | 0.00300 [0.00000, 0.00700] | 0.00100 [0.00000, 0.00300] | 0.97291 |
| Fast | Qwen | 0.84700 [0.82700, 0.86900] | 0.01100 [0.00200, 0.02000] | 0.00100 [0.00000, 0.00300] | 0.94661 |

*Tables 3 and 4. RAID production64 fractions and 1,000-draw domain-stratified
source-pair 95% intervals. Human invariance fixes attacked FPR to the clean value;
AUROC is descriptive. Source:
`results/raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json`,
`matrix`. Post-review acceptance:
`results/raid_three-detectors_post-review-acceptance_20261118-094109-022819.json`.*

Perplexity's clean AUROC of 0.93848 coexists with FPR 0.630 and abstention 0.001.
The frozen threshold flags 315/500 human texts. High ranking performance therefore
does not imply a suitable fixed operating point. Fast's FPR is 0.258 with
0.001 abstention. We retain these transferred settings rather than selecting a
new threshold from RAID labels.

All 12 primary contrasts appear in [Supplementary Table S2](/Users/zienzhu/Developer/humanizer-bench/paper/supplement.md).
Only three familywise intervals exclude zero, all for noise. Under Qwen,
perplexity-minus-Fast drop is 1.8 points, with familywise interval [0, 3.7],
compared with 2.55 [0.85, 4.25] in the main population. This does not establish
equal effects or a between-population interaction. Under noise the contrast
changes sign: RAID perplexity loses 4.0 points more than Fast [2.1, 6.0], whereas
main Fast loses 6.2 more. No global loss ranking follows.

The mechanism also differs operationally. RAID heuristic merging produces 69
new active errors and 55 corrected decisions; no newly incorrect text enters
neutral. String-change coverage is 499/500 for merge, 500 for noise, 92 for
synonym and 500 for Qwen. Coverage still does not establish fidelity. Domain
contrasts are descriptive: heuristic merge drop is 0.070 in news and -0.042 in
reviews. Source: RA, `contrasts`, `matrix[].transitions`, `rewrite_diagnostics`
and `by_domain`.

![All detector-pair accuracy-drop contrasts in the length-matched main and source-linked RAID studies.](/Users/zienzhu/Developer/humanizer-bench/paper/figures/detector_drop_contrasts_20261118-094654-963397.png)

*Figure 2. The complete 12-comparison family in each study. Positive means the
first detector loses more accuracy. Pointwise 95% and Bonferroni familywise 95%
intervals use 20,000 paired draws, with separate families for the two studies.
The shared horizontal scale is an accuracy fraction. RAID is accepted after
explicit precision review; its original automatic Gate remains failed. Sources:
P3 and RA, `contrasts`; rendering and acceptance bindings:
`results/paper_figures_20261118-094654-963397.json`. Exact numerical intervals
are also in Supplementary Tables S1 and S2.*

### 3.5 Neutral decisions and the human-only comparison

A current heuristic audit on 300 JFLEG learner sentences (Napoles et al., 2017)
returns exactly 0.5 on 298. Counting equality as an accusation yields FPR
298/300 (0.9933); strict comparison yields zero. Abstention is 0.9933 under both
conventions. The same-row
FPR difference has a paired 95% interval [0.98333, 1]. Neither apparent extreme
demonstrates useful machine-text sensitivity. This fresh audit is distinct from
an older example whose historical environment and score archive are incomplete.
Source: C3.

The separately documented historical perplexity study compares 294 learner
sentences with their own human fluency corrections. Learner FPR is 1/294,
correction FPR 7/294, and abstention 1/294 for each. Learners score more machine-like
in 36/294 pairs (12.2%; paired 95% CI [0.088, 0.163]). This direction opposes the
expected learner-disadvantage hypothesis in that sample. It is one detector,
one corpus, sentence level and a limited ordered sample under an older recorded
environment. Corrections are not independently sampled native authors, and
editing can change more than grammar. Low human-only FPR does not demonstrate
detection accuracy or fairness. Source: the explicitly permitted historical
`examples/nonnative_fpr.md`.

## 4. Discussion and limitations

P1 equalizes word and character lengths across collections; RAID links
generations to human source contexts. Genre and format remain uncontrolled in
P1, and length separation remains in RAID. Neither design alone identifies an
authorship effect.

Technical completion, effective coverage and meaning preservation require
separate assessment. Identity outputs reveal little about resistance to
rewriting; fluent outputs can change obligations or beneficiaries. The table
failure also shows a format limit before detector evaluation. Coverage, semantic
checks and technical failures belong beside performance estimates.

The neutral-state audit produces opposite-looking FPRs from one score vector.
Strict thresholding avoids accusations on neutral inputs without adding
authorship evidence. Neutral coverage is therefore necessary to interpret FPR.
The historical learner/correction study cannot establish the machine-text
sensitivity absent from a human-only evaluation.

In the length-matched main study, relative loss depends on the intervention.
Fast loses more than perplexity
under noise, whereas perplexity loses more under Qwen; both direct contrasts
exclude zero after the stated family correction. A single robustness ranking
would hide that reversal. The result concerns their full transformations,
including content drift, rather than an isolated style feature.

Threshold performance and score ordering can also diverge. Under merging, the
heuristic's accuracy falls while its AUROC increases from 0.607850125 to
0.611691125. This small descriptive increase does not cancel the classification
loss or establish improvement. Reporting both endpoints exposes the difference.
Source: the accepted main analyzed file, `matrix` and `contrasts`.

RAID makes the operating-point problem visible: perplexity retains high AUROC
while its false-positive rate rises substantially under its frozen threshold.
Its source links also retain measurable length and prefix-visibility differences.
Contrast uncertainty varies across conditions, and the studies differ in cohort
size and loss distributions. Differing significance counts alone cannot diagnose population interaction or replication
failure. The opposite noise loss ordering is a concrete descriptive warning
against general detector rankings. Meaning-preserving humanizer conclusions
would require qualified rewrites and stronger population controls.

The benchmark covers English and a few implementations whose likelihood
methods share one small surrogate. Labels are inherited, and length matching
selects common support rather than representative writing. RAID retains length
and scoring-cap differences and one repeated title/domain prompt. Quality
judgments are AI-assisted with visible model identity, not blinded human
annotations. Reused exploratory data and the revised confirmation target
preclude describing the quality programme as one unchanged preregistered test.
Bootstrap intervals omit unmeasured generator, domain, language and human-review
variation.

Complete text/score archives, simple-feature audits, effective coverage,
abstention reporting and direct paired comparisons make this local stress test
inspectable. They provide no general guarantee about authorship detectors or
humanizers.

## Evidence locations

The project evidence index, `paper/evidence.md`, supplies full filenames, JSON
keys and scope limits. The following aliases identify the measured sources used
above. The RAID sources retain the original automatic failure and the separate
post-review acceptance as different records.

| Alias | Source |
| --- | --- |
| P1A | `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json` |
| P1M | `results/hf-matched_length_none_20261117-2100.json` |
| P2 | `results/hf-matched_fast_detect_gpt_clean_20261117-2155.json` and its validation records |
| Q64 | `results/hf-matched_none_quality-pilot-qwen3-instruct-confirmation-dual_20261118-0420.decision.json` |
| MTF | `results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json` and its linked failed raw attempt |
| REG4 | `results/hf-matched_none_four-control-registration_20261118-0609.json` |
| P3 | `results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json` |
| RP | `results/raid_source-paired_none_20261118-0549.json` |
| RL | `results/raid_source-paired_length_none_20261118-0603.json` |
| RT | `results/raid_source-paired_tokenizers_none_20261118-0551.json` |
| C3 | `results/jfleg_heuristic_tiebreak-audit_20261117-2343.json` |
| ST | `results/hf-matched_perplexity+fast_detect_gpt_scoring-token-audit_20261118-074028-652049.json` |
| RST | `results/raid-source-paired_perplexity+fast_detect_gpt_scoring-token-audit_20261118-090604-962288.json` |
| RA | `results/raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json` |
| RR | `results/raid_three-detectors_precision-review_20261118-092704-427875.json` |
| RV | `results/raid_three-detectors_post-review-acceptance_20261118-094109-022819.json` |

## References

Bao, G., Zhao, Y., Teng, Z., Yang, L., and Zhang, Y. (2024). *Fast-DetectGPT:
Efficient Zero-Shot Detection of Machine-Generated Text via Conditional
Probability Curvature*. ICLR. Archived primary version:
[arXiv 2310.05130v3](https://arxiv.org/abs/2310.05130v3).

Dugan, L., Hwang, A., Trhlik, F., Ludan, J. M., Zhu, A., Xu, H., Ippolito, D., and
Callison-Burch, C. (2024). *RAID: A Shared Benchmark for Robust Evaluation of
Machine-Generated Text Detectors*. ACL.
[Primary paper](https://aclanthology.org/2024.acl-long.674/).

Liang, W., Yuksekgonul, M., Mao, Y., Wu, E., and Zou, J. (2023). *GPT detectors
are biased against non-native English writers*. Patterns 4(7), 100779.
DOI: 10.1016/j.patter.2023.100779.
[Published article](https://pmc.ncbi.nlm.nih.gov/articles/PMC10382961/).

Mitchell, E., Lee, Y., Khazatsky, A., Manning, C. D., and Finn, C. (2023).
*DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability
Curvature*. ICML, PMLR 202, 24950-24962.
[Primary paper](https://proceedings.mlr.press/v202/mitchell23a.html).

Napoles, C., Sakaguchi, K., and Tetreault, J. (2017). *JFLEG: A Fluency Corpus
and Benchmark for Grammatical Error Correction*. EACL, Short Papers, 229-234.
[Primary paper](https://aclanthology.org/E17-2037/).
