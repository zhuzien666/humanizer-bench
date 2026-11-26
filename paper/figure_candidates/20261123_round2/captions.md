# Captions (outside the figure artwork)

## Selected old Fig2 C, compact revision

Recall after v2b rewriting versus actual held-out human false-positive rate at the three frozen working points. Each task contains 60 shared human references and 180 AI rewrites pooled across Qwen, Mistral and Gemma. All 24 points and 48 marginal Wilson 95% intervals are unchanged from the selected C refinement, as are the data limits, semantic colors and working-point marker encodings. Total abstention is 0/240 at every point. Only the panel spacing, outer margins and overall height change; frame clearance is preserved. The points are discrete operating points, not an ROC curve. Strict and FPR05 are fitted development targets, not guarantees of test FPR.

## Old Fig1 | Threshold transfer

Human false-positive rates on the development split (Dev) and the held-out Car-Free Cities (Cars) and Exploring Venus (Venus) tasks, for four detectors and three fixed working points. Each split has 60 human essays. Points and Wilson 95% intervals are copied unchanged from the registered development statistics and the held-out statistics. Default uses score > 0.5. Strict and FPR05 have zero and three development exceedances, respectively; these fitted targets do not guarantee corresponding test FPRs. Humans shared across generators are shown once. Human abstention is 0/60 for every displayed detector-split combination. The common FPR viewport is 0-50%, with padding, and contains every interval. A separates detectors; B separates working points and encodes detector identity by both color and shape. No connecting curve or new uncertainty estimate is implied.

Sources: results/v3_expansion/registrations/v3_batch4_registration.json, results/v3_expansion/batch4/batch4_statistics.json

## Old Fig3 | Ranking robustness

Pooled AUROC before transformation (Clean), after sentence merging (Merge), and after the new paragraph-level instruction rewrite (v2b), for each task and detector. Each task contains 60 human references and 180 AI texts pooled across Qwen, Mistral and Gemma. Error bars are the archived class-stratified bootstrap 95% intervals (4,000 resamples, seed 0). The dashed 0.5 line marks chance ranking, not a plotting grid. All retained outputs and neutral scores remain in the analysis; whole-document abstention is 0/240 in the displayed cells. AUROC describes ordering, not frozen-threshold recall, and no between-condition significance is inferred from marginal interval overlap. The same 24 estimates and intervals appear in both layouts.

Sources: results/v3_expansion/batch4/batch4_statistics.json

## Old Fig4 | Historical score distributions

Historical clean-score distributions for the Fast-DetectGPT full-text variant (Fast) and HC3 RoBERTa (HC3), separated by generator. Each generator view contains 30 AI essays and the same 30 human references; shared humans are repeated only for within-panel comparison, not counted as independent replications. A shows empirical cumulative distributions without smoothing. B shows every saved score; boxes span the interquartile range, the internal line is the median, and whiskers extend to the most extreme values within 1.5 IQR. Dots outside whiskers remain displayed. Dot stacking changes only the categorical lane, never the score. Dashed vertical lines mark the unchanged strict score > 0.5 decision threshold. Fast uses a linear score axis; HC3 uses symlog with a linear region below 0.01, explicitly identified in the panel titles. HC3 clean Qwen AUROC is 1.0 while recall is 1/30 at 0.5; FPR is 0/30 and abstention 0/60 for that cell. These historical diagnostics are not the new v2b experiment.

Sources: results/portable/20261121-200424-844356/humanizer-essay-demo.zip, results/v3_mining/v3_mining_review_candidate.zip

## Old Fig5 | First chunk versus full text

Historical decisions using the first saved chunk (open circles) or the character-weighted mean over all saved chunks (filled squares), at the frozen strict score > 0.5 threshold. Within each detector, the Human FPR category shows false positives among the 30 shared human references; every other category shows AI recall among 30 essays for the named generator and condition. Clean, merge and instruction retain their historical meanings; instruction here is the original control, not v2b. Error bars are the archived Wilson 95% intervals. First/full observations use the same texts and are not independent. Abstention is 0/60 for every displayed strategy-cell combination. Both candidates contain the same 28 estimates and intervals, with human FPR deduplicated across conditions and generators. These adapted full-text scores are not claimed to be the original native document-level detector methods.

Sources: results/v3_mining/chunk_aggregation_sensitivity.json, results/v3_mining/v3_mining_review_candidate.zip

## Old Fig6 | Transitions and edit intensity

Historical transition counts and per-item editing intensity at the unchanged strict score > 0.5 threshold. Each detector-generator-transformation cell contains all 30 AI essays, including outputs unchanged or changed only in formatting. Lost denotes TP to FN and Recovered denotes FN to TP. In A, hatching denotes Lost and solid fill denotes Recovered; unshown bars have count zero. In B, all four transition counts are displayed and every row sums to 30; TP/FN refer to the clean and rewritten decisions in that order. Scatter panels retain all 240 detector-specific paired records across both rewrite controls, without jitter or fitted trends. Horizontal coordinates are the archived whitespace-token dissimilarity and vertical coordinates are rewritten minus clean score. A uses generator marker shapes and edit-category fills; B facets generators and uses edit-category marker shapes. The common x-axis extends to 50% and contains all observations (maximum below 46.6%). Edit categories are post hoc descriptions, not fidelity certification or causal evidence. The historical instruction control is not the new v2b rewrite.

Sources: results/v3_mining/transition_anatomy.json, results/v3_mining/v3_mining_review_candidate.zip

## Old FigA1 | Nested cohort comparison

Nested Car-Free Cities views with matched generator composition. The smaller view contains 30 human essays and 60 AI texts (30 each from Qwen and Mistral); the expanded view contains 60 humans and 120 AI texts. Both Clean and the new v2b rewrite are shown, including newly generated v2b outputs for the historical-source subset; no legacy Gemma cohort is implied. Recall uses the unchanged development-frozen FPR05 thresholds and archived Wilson 95% intervals. AUROC uses the archived class-stratified bootstrap 95% intervals (4,000 resamples, seed 0). A facets conditions and metrics, with marker fill/shape distinguishing cohorts. B facets conditions and detectors, with marker fill/shape distinguishing metrics and the horizontal axis identifying cohort size. All 32 estimates and intervals are identical across candidates. Whole-document abstention is 0/90 in the smaller view and 0/180 in the expanded view. Samples overlap and are descriptive, not independent replications; no difference intervals are manufactured from marginal intervals.

Sources: results/v3_expansion/batch4/batch4_statistics.json
