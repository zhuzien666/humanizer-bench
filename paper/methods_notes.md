# Methods notes for the quality-limited stress study

These are writing and audit notes, not the final Methods section. Completed numerical anchors below were reread from the named result files. P3 and RAID sample sizes, archive counts and interval settings are **design targets**, not assertions that the corresponding run or Gate has completed. Do not insert attack effects, transferred accuracy or a successful Gate until the final measured archives and separate decisions have been checked.

The operative P3 design is [p3_limited_protocol.md](/Users/zienzhu/Developer/humanizer-bench/docs/p3_limited_protocol.md) and [p3_limited.json](/Users/zienzhu/Developer/humanizer-bench/scripts/configs/p3_limited.json). The earlier four-attack protocol and all unsuccessful quality studies remain part of the history. A completed pressure-test matrix does not retroactively qualify a readable, meaning-preserving humanizer.

## Population and the P1 length audit

The initial mixed corpus assigned the human label to `fancyzhx/ag_news` text and the machine label to `tatsu-lab/alpaca` outputs. These are corpus-provided class assignments, not a controlled comparison of the same authors, prompts, topics or genres. The corpus loader uses the train split, `text` for AG News and `output` for Alpaca. Cite the recorded source identities, candidate-pool hashes and selected text hashes, rather than assuming a later Hub download is identical.

P1 measured whitespace-word count, `len(text.split())`, and Unicode code-point count, `len(text)`. Distribution summaries use Hyndman–Fan type-7 quartiles, exact discrete overlap \(\sum_l\min\{p_0(l),p_1(l)\}\), fixed-bin overlap and the empirical KS distance. Histogram overlap depends on its saved edges and is not a held-out classification rate.

The supervised length probes were a training-accuracy-optimal decision stump and a histogram classifier with training-fold quantile boundaries and class frequencies. The original audit used five stratified held-out folds, seed zero; boundaries and scores were fitted only on training folds. The histogram can distinguish both short and long tails, unlike a single threshold. Saved fold assignments and predictions permit reanalysis without fitting or running a detector again. The reported bootstrap of fixed out-of-fold predictions does not include refitting uncertainty. A bin frequency of one half is a supervised class tie, not the detector's operational abstention.

Useful completed anchors:

| Quantity | Verified value | Result and JSON key |
| --- | ---: | --- |
| Original word-only histogram OOF accuracy | 0.794 | `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`, `length_classifiers.words.histogram.accuracy` |
| Its accuracy advantage over fixed perplexity | 0.078; paired interval approximately [0.053, 0.108] | same file, `length_classifiers.words.histogram.accuracy_minus_perplexity` and `accuracy_difference_paired_ci_95` |
| Original word-count exact overlap | 0.359 | same file, `length_distributions.words.exact_overlap` |
| Original word-count KS distance | approximately 0.425 | same file, `length_distributions.words.ks_distance` |

These diagnostics supported replacing the original corpus before P2. They do not show that every perplexity advantage was a length artifact. The original sample's exact-word-matched subset still separates under perplexity; it also changes the target population and leaves topic/genre uncontrolled. Use `results/hf-mixed_length+mechanisms_decision_20261117-2055.json`, `corpus_decision.not_supported`, when stating that boundary.

The replacement uses the full available train pools and matches **jointly** on whitespace-word and Unicode-character counts. Within sorted joint-length cells, seeded shuffling pairs classes without replacement; the shuffled pair sequence supplies the requested test prefix. Pair IDs and candidate IDs are saved. Both members of each pair stay in the same diagnostic fold. The pair is a length-control block, not a semantic rewrite, shared prompt, or natural human/machine counterpart.

| Frozen-corpus quantity | Verified value | `results/hf-matched_length_none_20261117-2100.json` key |
| --- | ---: | --- |
| Actual rows and class allocation | 4,000; 2,000 per class | `corpus.n`, `corpus.counts_by_label` |
| Available / selected joint-length pairs | 15,406 / 2,000 | `matching.available_pairs`, `matching.selected_pairs` |
| Both classes' word Q1 / median / Q3 | 27 / 40 / 53 | `distributions.words.by_label["0"]` and `["1"]` |
| Both classes' character Q1 / median / Q3 | 165 / 243 / 322 | `distributions.characters.by_label["0"]` and `["1"]` |
| Exact word and character overlap; KS | 1 / 1; 0 / 0 | `distributions.words` and `distributions.characters`, `exact_overlap`, `ks_distance` |
| Stump/histogram accuracy and AUC | 0.5 for both features/models | `length_classifiers.words/characters.stump/histogram.accuracy/auc` |

The saved corpus-file SHA256 is `fd95845cf0c1062069642cefcd9e9d2afce391fbbd78fa86880aab5b5c2e2f1f` (`corpus_artifact.sha256`). This differs from `corpus.sha256`, which hashes canonical Example fields. Do not interchange those two hash definitions. The separate `results/hf-matched_validation_none_20261117-2101.json` records duplicate, identity and pairing checks.

Exact balance makes the chosen length probes uninformative by construction when pairs remain together in folds. This is a control check, not evidence of authorship discrimination. Common-support selection, genre/topic, task, generator mixture, tokenized length and other stylistic differences remain limitations. The empirical matching does not identify the causal effect of length.

## Detector definitions and operational scores

Use the three recorded algorithms: the sentence-length-variation heuristic, autoregressive perplexity, and analytical Fast-DetectGPT with a small surrogate. The heuristic is a simple fixed-prior baseline, not a trained state-of-the-art detector. It measures the population standard deviation of regex sentence lengths divided by their mean and applies its fixed logistic transform. Short/insufficient-sentence input can be neutral. Perplexity is the exponential of the model's average next-token negative log likelihood, followed by the implementation's fixed stable logistic transform; more predictable text scores as more AI-like. Its reference and slope are not refitted in this study. Implementation identities are covered by the experiment's `provenance.core_sha256`; the underlying files are [heuristic.py](/Users/zienzhu/Developer/humanizer-bench/humanizer_bench/detectors/heuristic.py) and [perplexity.py](/Users/zienzhu/Developer/humanizer-bench/humanizer_bench/detectors/perplexity.py).

Perplexity and Fast-DetectGPT use the same pinned `distilbert/distilgpt2` checkpoint, revision `2290a62682d06624634c1f46a6ad5be0f47f38aa`. They are two statistics from a shared base model, not independent pretrained-model families. Heuristic versus LM-based methods is the broader family contrast. The small Fast-DetectGPT configuration is not a reproduction of the published larger-model benchmark and does not access Alpaca's actual source generator.

For the self-reference analytical statistic, let \(p_t(v)\) be the surrogate's conditional token distribution under the original prefix, and let \(\ell_t=\log p_t(x_{t+1})\). Compute

\[
\mu_t=\sum_v p_t(v)\log p_t(v),\qquad
\sigma_t^2=\sum_v p_t(v)(\log p_t(v)-\mu_t)^2,
\qquad z=\frac{\sum_t(\ell_t-\mu_t)}{\sqrt{\sum_t\sigma_t^2}}.
\]

The first token supplies context; labels and logits are shifted by one position. Alternative tokens retain the observed prefixes. Model inference is CPU float32; the production conditional moments are evaluated in centered float64 from the same logits. The score guard and token cap are recorded in the P2 result: minimum five English regex words, at least one scored next-token position, and a 512-token cap (`config.signal_rules`, `config.model.max_length`). Zero conditional variance abstains; nonfinite arithmetic fails rather than becoming an abstention.

Throughout the project, exact API score `0.5` is the operational no-evidence state. The accusation rule is strictly `score > 0.5`, and abstentions remain in accuracy/FPR denominators. On machine rows, an abstention is therefore a missed detection; on human rows it is not an accusation. Every accuracy and FPR must be accompanied by abstention. The score scale is not a calibrated authorship probability. Fast-DetectGPT valid decision-boundary ties are displaced just below neutral so a genuine valid tie is not mislabeled as missing evidence.

## P2 calibration, correctness and precision sensitivity

The decision threshold was learned once on a disjoint development set of 400 length-matched pairs, then frozen before the 2,000-pair test (`results/hf-matched_fast_detect_gpt_clean_20261117-2155.json`, `config.development_pairs`, `config.test_pairs`, `calibration.n`, `gate.n`). Development construction excludes test candidate IDs and exact text hashes and rejects development duplicates. This is supervised scalar calibration of a zero-shot statistic; do not call the resulting classifier entirely uncalibrated or unsupervised.

Higher raw discrepancy is fixed as more AI-like. Calibration maximizes all-row balanced accuracy over midpoints and exterior cutoffs; genuine abstentions predict human. Ties choose the higher cutoff. The operational mapping is a stable, uncalibrated sigmoid of raw discrepancy minus the cutoff. Author demo probability parameters from other models are not borrowed. The primary cutoff is `-0.3237347833091946` (`calibration.criterion_threshold`); neither P3 attacks nor RAID may refit it.

Gate P2 required the lower percentile-bootstrap bounds of both operational AUROC and fixed-cutoff accuracy to exceed chance. Pair-block resampling retains both labels and conditions on the already frozen calibration; it does not integrate over new development-set fits. The recorded result passed: accuracy `0.8715` and AUROC `0.94292375` (`gate.accuracy`, `gate.auc`, `gate.gate_passed`). These clean measurements are not attacked robustness results or external generalization evidence.

Keep the original failed cross-precision conformance record visible. The revised check compares local and pinned-author formulas on **the same captured logits cast to float64**; it does not rerun the LM in float64 or simply loosen the old mixed-precision tolerance. Diagnosis and author-conformance records are `results/hf-matched_fast_detect_gpt_precision-diagnosis_20261117-2151.json` and `results/hf-matched_fast_detect_gpt_author-validation_20261117-2152.json`. The numerical-policy scope is [p2_numerical_policy.md](/Users/zienzhu/Developer/humanizer-bench/docs/p2_numerical_policy.md).

The separate same-forward float32 branch is a sensitivity analysis. Its own counterfactual cutoff is fitted only on development32 and never replaces production64. P2's `precision_audit.counterfactuals` retains exact flip IDs, paired metric differences and gate decisions; `precision_audit.complete`, `materiality_flag` and `review_required` were respectively true, false and false. This finding covers the recorded clean cohort only. Reassess the archived attacked conditions before accepting P3; do not infer future numerical invariance from P2 or treat an invalid float32 diagnostic as genuine production abstention.

## P3: five prespecified quality-limited controls

The final design keeps the original structural merge, character noise, original greedy English/French/English Marian round trip and original conservative WordNet substitution, then adds the one fixed Qwen3 instruction-model rewrite. Exact rates, seeds, revisions, dictionary hash and literal Qwen messages are in the final config. The LM detector cutoff and P1 population do not change. No detector outcome selects these arms.

The readable-attack qualification history is negative evidence, not a successful gate hidden behind a new name. For example, the one-shot Qwen supplementary decision records conservative positive-core/no-degradation joint `45/64`, below its required `58`, and severe row `341` in either review (`results/hf-matched_none_quality-pilot-qwen3-instruct-confirmation-dual_20261118-0420.decision.json`, `review_summaries.conservative.joint_core_and_not_degraded`, `screen.required.joint_core_and_not_degraded_both_min`, `review_summaries.conservative.severe_error_any_review_row_ids`). Source-first inventories, two separately saved AI reviews, exact drift spans and disagreements remain available. The source-relative beneficiary change is an error even if it plausibly repairs a defective source claim.

The subsequent user authorization changes the study role to **quality-limited stress controls**; it does not relabel old changed/uncertain outputs, pass the old two-stage qualification, or establish a realistic humanizer. Noise is deliberately destructive and unrealistic as readable rewriting. Original WordNet can have very low effective coverage; a small drop under an ineffective attack is not robustness to successful synonym humanization. MT and Qwen may change substantive content. Attack strength is not equalized by nominal rates or matching sample counts.

Design targets, not completed-result assertions: all frozen P1 rows; attacks applied independently to clean machine text; human text untouched; one complete rewrite per machine row per arm shared byte-for-byte across detectors; 72,000 score records and 10,000 rewrite records. Save exact source identities, raw/final text, scores, neutral status, model/runtime settings, hashes and failure diagnostics. Do not drop identities or poor-quality rewrites, compose attacks, select a successful candidate, or use development-pilot outputs as test rewrites. Cache reuse requires complete hash/configuration/identity agreement.

Let \(A_d^0\) and \(A_d^a\) be clean and attacked accuracy for detector \(d\), and define \(\Delta_{d,a}=A_d^0-A_d^a\). The primary direct contrast is \(\Delta_{d,a}-\Delta_{e,a}\), positive when the first detector loses more accuracy. Resampling units are saved P1 pair IDs. Retain both members and all aligned detectors/conditions in each draw. Existing `bootstrap_ci_diff` is applied with a block-flattening accuracy metric for drops and aligned per-pair loss vectors for direct contrasts. Do not subtract marginal confidence bounds or infer an interaction from one significant cell and one nonsignificant cell.

Prespecified settings in the final protocol: cell intervals use 1,000 resamples; the family of all three detector pairs across five arms has 15 accuracy-drop contrasts, using 20,000 resamples, seed zero. Report pointwise percentile intervals and Bonferroni familywise intervals with per-contrast confidence `1 - 0.05/15`. AUROC, class-state transitions, word/character changes, coverage and precision branches are descriptive/diagnostic endpoints. They cannot become post-hoc primary tests because they look favorable.

Because human inputs do not change, invariance of their text and scores is a validation requirement; per-condition FPR differences are not a measured human rewrite effect. Keep AI active-human predictions and AI abstentions separate. The initial transition analysis supports an operational distinction, not a causal account of signal destruction or contamination (`results/hf-mixed_length+mechanisms_decision_20261117-2055.json`, `mechanism_decision.claim_supported`).

The eventual Gate must compare archives with the **pre-run registration**, reconstruct every metric/interval, verify the complete grid and human invariance, and resolve numerical review flags. A script's completed status is not Gate acceptance. Keep stress-matrix completion and readable-attack qualification in separate fields.

## RAID: planned source-linked transfer check, not length matching

Use the final RAID registration and corpus manifest when they exist. The current [raid_protocol_draft.md](/Users/zienzhu/Developer/humanizer-bench/docs/raid_protocol_draft.md) is a design draft, not a source of detector outcomes. Its earlier four-arm/twelve-cell and quality-validated wording must be superseded by the final five-control scope before inference.

The draft targets 500 unique human/AI source pairs, split equally between news and reviews, using one fixed `gpt3`/sampling/no-repetition-penalty/clean condition in the labeled train release. Those are **selection targets**, not an assertion of an achieved cohort. Join AI `source_id` to human `id`, require human/source identity and matching domain/title, exclude overlaps with the P1/P2/numerical-probe texts, preserve source UUIDs, and record exact candidate counts and selection hashes. Never zip rows, use an incomplete preview as a full candidate pool, or change generator/domain after seeing scores.

The archived author code constructs a generation prompt from a source title/domain. These are **title/domain-linked pairs**, not semantic corrections or identical-prefix continuations. They do not remove length differences. The publisher CSV's actual byte hash is the identity of the downloaded snapshot; a Hugging Face revision must not be claimed to pin unrelated publisher-hosted bytes. References and retrieval provenance are local under `references/raid/` and `results/raid_none_source-download_20261118-0538.json`.

Transfer all detector thresholds, token caps, model/resource pins and the finalized five controls unchanged. Audit class word/character/token lengths, overlap, KS and pair-grouped length probes; do not crop/re-pair to improve those findings. Bootstrap natural source pairs **within domain**, retaining each domain allocation, both labels and every condition. These blocks have a different scientific meaning from P1's artificial length blocks. The final source-pair/stratified implementation and sample sizes require a frozen RAID manifest and protocol before inference.

The final P3 protocol declares a separate 15-contrast RAID family. Do not combine the most favorable result from either corpus into an undeclared confirmatory claim. Transfer under one generator and two domains is not all-RAID, all-decoder, all-language or leaderboard performance, and the P1-calibrated threshold is not an official RAID calibration. No transferred numerical result is supplied in these notes.

## C2 and C3: different questions, different evidence

**C2 is the legacy sentence-level learner/correction comparison.** Its allowed historical source is [examples/nonnative_fpr.md](/Users/zienzhu/Developer/humanizer-bench/examples/nonnative_fpr.md), especially “Matched sample,” “Measured result” and “Reproduce.” Do not invent a result-JSON key for that old run or silently describe its environment as the current one. The repository plan explicitly permits this historical document; this note does not restate its outcome numbers as a fresh measurement.

Both members of each C2 pair are human. Build pairs by adjacency and the correction source tag, retaining only a usable first nonblank differing correction. The loader limit counts emitted examples, not pairs; separate-list zipping misaligns after a missing correction. The paired score-win statistic is the indicator that the learner's score exceeds its own correction's score. Its paired-example interval is not an interval for the difference in FPRs. Corrections are fluency edits rather than independently sampled native authors; editing can affect content as well as grammar. Preserve the one-detector, one-corpus, sentence-level, finite ordered-sample scope. Human-only low FPR does not measure sensitivity to machine text or prove fairness.

**C3 is the current-version decision-rule accounting audit.** Its primary evidence is `results/jfleg_heuristic_tiebreak-audit_20261117-2343.json`, not a reconstruction of the old missing score archive. On its learner-only cohort, `results[0].n=300`, `neutral_count=298`, strict false positives are zero and inclusive false positives are 298 (`strict.false_positives`, `inclusive.false_positives`). Both policies' abstention is `0.9933333333333333`; the inclusive-minus-strict FPR difference is the same, with row-paired interval `[0.9833333333333333, 1.0]` (`fpr_difference_inclusive_minus_strict`, `fpr_difference_paired_ci95`). The difference comes from the rule applied to the same archived scores, not a changed detector.

The mixed learner/correction view needs source blocks. `results/jfleg_heuristic_tiebreak-audit-validation_20261117-2343.json`, `combined_cohort_primary_source_block_inference`, records 600 rows as 294 two-member blocks plus 12 singletons, 306 blocks total. Its `fpr_difference_source_block_paired_ci95` is `[0.9883527454242929, 1.0]`, with existing `bootstrap_ci_diff`, 4,000 resamples and seed zero (`method`). The original row-paired mixed-view interval remains archived but is not the primary interval. The numerical closeness of those intervals is not evidence that source clustering is unnecessary or always widens uncertainty.

The audit's score-artifact row count includes overlapping views; it is not the number of independent sentences/studies. Its high human-only strict accuracy is largely neutral predictions counted as human. Do not mix the historical perplexity C2 learner FPR with the old heuristic example's strict FPR, or claim that the current C3 rates reproduce the old environment. C3 concerns this project's defined no-evidence state and reporting convention, not every probability model's threshold tie.

## Claims the Methods cannot license

- Length matching does not remove genre/topic, task or tokenizer-length confounding, and P1 pairs are not content counterfactuals.
- Direct detector-drop contrasts describe the specified intervention/algorithm/population combination; performance differences do not identify a linguistic signal's causal role.
- Quality-limited rewrites measure the entire intervention, including content drift. They do not isolate style or establish strict-equivalence humanizer robustness.
- AI-assisted, nonblinded quality review and a limited confirmation sample do not establish human consensus or full-corpus fidelity.
- Calibration, source families, sample domains and surrogate-model choices constrain external validity. Neither P2 nor a later RAID check is a published-model or whole-benchmark reproduction.
- Planned counts, conditional cost extrapolations, software-test success and technical archive validation are not detector efficacy measurements.

Before final paper assembly, replace pending P3/RAID statements only from their accepted analyzed JSONs and Gate decisions. Keep the exact file/key next to every numerical table; do not cite this note or the evidence index as the underlying measurement.
