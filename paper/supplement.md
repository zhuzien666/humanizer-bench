# Supplementary primary contrasts

## Table S1. Length-matched main study

Every detector pair under every registered control is included. Values are
fractions; a positive contrast means the first detector loses more accuracy.
Pointwise 95% and Bonferroni familywise 95% percentile intervals use 20,000 paired
resamples of length blocks, seed 0, one family of 12. They condition on fixed archived
models, calibration and transformations. Detector labels: Fast is the
small-surrogate analytical Fast-DetectGPT variant, not published-model settings.

Source:
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json`,
`contrasts`; SHA256
`4ad459beb4996f02dead23947fce5b15e1ee959a28a9180ac5cdd85c6497a13f`.
Main validation record:
`results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json`.

| Control | Drop(A) − drop(B) | Estimate | Pointwise 95% CI | Familywise 95% CI |
| --- | --- | --- | --- | --- |
| Merge | Heuristic − Perplexity | 0.03525 | [0.02100, 0.05000] | [0.01450, 0.05650] |
| Merge | Heuristic − Fast | 0.04700 | [0.03300, 0.06100] | [0.02700, 0.06750] |
| Merge | Perplexity − Fast | 0.01175 | [0.00450, 0.01900] | [0.00100, 0.02275] |
| Noise | Heuristic − Perplexity | -0.36175 | [-0.37125, -0.35175] | [-0.37575, -0.34725] |
| Noise | Heuristic − Fast | -0.42375 | [-0.43150, -0.41575] | [-0.43525, -0.41150] |
| Noise | Perplexity − Fast | -0.06200 | [-0.07250, -0.05150] | [-0.07725, -0.04675] |
| Synonym | Heuristic − Perplexity | -0.00350 | [-0.00550, -0.00175] | [-0.00650, -0.00125] |
| Synonym | Heuristic − Fast | -0.00300 | [-0.00500, -0.00125] | [-0.00575, -0.00050] |
| Synonym | Perplexity − Fast | 0.00050 | [-0.00175, 0.00275] | [-0.00275, 0.00375] |
| Qwen | Heuristic − Perplexity | -0.09175 | [-0.10325, -0.08025] | [-0.10800, -0.07575] |
| Qwen | Heuristic − Fast | -0.06625 | [-0.07650, -0.05625] | [-0.08100, -0.05175] |
| Qwen | Perplexity − Fast | 0.02550 | [0.01400, 0.03700] | [0.00850, 0.04250] |



## Table S2. Source-linked RAID transfer

All 12 contrasts use 20,000 independent within-domain source-pair draws, seed 0,
one separate family of 12. Positive means the first detector loses more accuracy.
These are the registered production64 estimates. The original automatic Gate
remains failed at a numerical-review trigger; the explicit archive-only
post-review acceptance retains that flag and verifies every remaining check.
Absolute metric sensitivity remains reported in the main paper and review.

Source: `results/raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json`, `contrasts` (SHA256 `e8fbcd3e4d3da10ae5ee68e33389ef79bb969ed38e566058d0ba1c3b2fd4a71d`).
Acceptance: `results/raid_three-detectors_post-review-acceptance_20261118-094109-022819.json`.

| Control | Drop(A) − drop(B) | Estimate | Pointwise 95% CI | Familywise 95% CI |
| --- | --- | --- | --- | --- |
| Merge | Heuristic − Perplexity | -0.01800 | [-0.04200, 0.00700] | [-0.05400, 0.01700] |
| Merge | Heuristic − Fast | -0.02600 | [-0.05000, -0.00200] | [-0.06200, 0.00900] |
| Merge | Perplexity − Fast | -0.00800 | [-0.02300, 0.00700] | [-0.03000, 0.01400] |
| Noise | Heuristic − Perplexity | -0.49300 | [-0.49800, -0.48800] | [-0.49900, -0.48500] |
| Noise | Heuristic − Fast | -0.45300 | [-0.46500, -0.44000] | [-0.47100, -0.43300] |
| Noise | Perplexity − Fast | 0.04000 | [0.02700, 0.05400] | [0.02100, 0.06000] |
| Synonym | Heuristic − Perplexity | -0.00200 | [-0.00500, 0.00000] | [-0.00700, 0.00000] |
| Synonym | Heuristic − Fast | -0.00300 | [-0.00700, 0.00000] | [-0.00900, 0.00000] |
| Synonym | Perplexity − Fast | -0.00100 | [-0.00500, 0.00300] | [-0.00800, 0.00500] |
| Qwen | Heuristic − Perplexity | -0.02700 | [-0.04600, -0.00800] | [-0.05500, 0.00000] |
| Qwen | Heuristic − Fast | -0.00900 | [-0.02600, 0.00800] | [-0.03300, 0.01600] |
| Qwen | Perplexity − Fast | 0.01800 | [0.00600, 0.03100] | [0.00000, 0.03700] |
