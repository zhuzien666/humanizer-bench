# A Local Audit of AI-Text Detector Evaluation: Length, Abstention, and Transformation Quality

*Working manuscript. The registered four-control stress experiment is running;
its measured table and the subsequent RAID detector results are not yet available.*

## Abstract

<!-- Complete from the archived main/RAID measurements and their Gate decisions. -->

## 1. Introduction

AI-text detector evaluation depends on corpus labels, text transformations,
score interpretation and uncertainty estimates. Length differences can separate
collections, edits can change content as well as style, and threshold conventions
can turn neutral scores into accusations. An accuracy figure alone cannot
establish the authorship capability a reader might infer.

We audit these choices in a small, fully local benchmark containing a
sentence-length-variation heuristic, a perplexity score and an analytical
Fast-DetectGPT variant using one small pretrained language model. This
reconstructable evaluation concerns these implementations, not commercial
systems or general detection performance.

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

The Fast-DetectGPT variant follows Bao et al.'s (2024) analytical conditional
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
contrast is drop(A) − drop(B), positive when A loses more accuracy. The primary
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
not include retraining or calibration uncertainty. Independent Gate checks bind
complete archives to the registrations and reconstruct point estimates and
transitions. CI checks verify the frozen implementation, paired method, draws,
family and interval structure, without claiming a second independent resampling
of every interval. Sources: RP and RL.

## 3. Results

### 3.1 Length separation and its control

On the initial sample, the word-only histogram classifier reaches 0.794
held-out accuracy, exceeding fixed perplexity by 0.078 (paired 95% interval about
[0.053, 0.108]). Exact word-count overlap is 0.359. This supported replacing the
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
change. Readability does not degrade on 64/64 and 61 outputs are effective
paraphrases. Even accepting every eligibility dispute yields only 50/64. Source:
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

<!-- Insert the measured analyzed JSON, Gate decision, full matrix and direct
contrast interpretation after the running registered experiment completes. -->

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

<!-- Insert archived RAID detector/attack transfer estimates after inference. -->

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

<!-- Add the measured primary-contrast and transfer interpretation here after
the complete archives and numerical reviews are available. -->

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
above; future main/transfer result identifiers will be added only after they
exist and pass their separate validation.

| Alias | Source |
| --- | --- |
| P1A | `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json` |
| P1M | `results/hf-matched_length_none_20261117-2100.json` |
| P2 | `results/hf-matched_fast_detect_gpt_clean_20261117-2155.json` and its validation records |
| Q64 | `results/hf-matched_none_quality-pilot-qwen3-instruct-confirmation-dual_20261118-0420.decision.json` |
| MTF | `results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json` and its linked failed raw attempt |
| REG4 | `results/hf-matched_none_four-control-registration_20261118-0609.json` |
| RP | `results/raid_source-paired_none_20261118-0549.json` |
| RL | `results/raid_source-paired_length_none_20261118-0603.json` |
| RT | `results/raid_source-paired_tokenizers_none_20261118-0551.json` |
| C3 | `results/jfleg_heuristic_tiebreak-audit_20261117-2343.json` |

## References

Bao, G., Zhao, Y., Teng, Z., Yang, L., and Zhang, Y. (2024). *Fast-DetectGPT:
Efficient Zero-Shot Detection of Machine-Generated Text via Conditional
Probability Curvature*. ICLR. Archived primary version:
[arXiv 2310.05130v3](https://arxiv.org/abs/2310.05130v3).

Dugan, L., Hwang, A., Trhlik, F., Ludan, J. M., Zhu, A., Xu, H., Ippolito, D., and
Callison-Burch, C. (2024). *RAID: A Shared Benchmark for Robust Evaluation of
Machine-Generated Text Detectors*. ACL.
[Primary paper](https://aclanthology.org/2024.acl-long.674/).

Napoles, C., Sakaguchi, K., and Tetreault, J. (2017). *JFLEG: A Fluency Corpus
and Benchmark for Grammatical Error Correction*. EACL, Short Papers, 229-234.
[Primary paper](https://aclanthology.org/E17-2037/).
