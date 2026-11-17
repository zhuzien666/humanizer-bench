# Research findings

## P1 corpus judgment

**Verdict: the raw Alpaca/AG News sample has substantial length confounding.**
The fixed word-histogram probe has held-out accuracy 0.794 versus perplexity's 0.716;
the paired accuracy difference CI is [0.053, 0.108]. It will be replaced by a fixed
joint word/character-length matched corpus before P2. Perplexity AUC remains 0.9101 on
the original sample's exact-word-count matched subset, so the evidence does not support
calling all its separation a length artifact. Genre, topic and common-support selection
remain limitations.

Evidence: `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`;
decision: `results/hf-mixed_length+mechanisms_decision_20261117-2055.json`.

## P0 mechanism judgment

**Verdict: the proposed distinction is partly supported.**
Heuristic sentence merging produces 65 correct-to-abstention losses, 69 losses among
judged texts, and 75 corrections. Its 84 new abstentions also include 19 already
incorrect rows; all 84 trigger the sentence-count guard. Perplexity keeps the same
138 abstaining row IDs and suffers only new judged false negatives (39 after merging,
492 after noise). This is operational accounting, with limited causal interpretation.

The same result and decision files contain full transition tables and row IDs.
`docs/p1_report.md` is the report. Noise remains a destructive control; readable
attacks must support practical C1 claims. No claim about realistic humanizer robustness
is confirmed by this checkpoint.

## Fixed P1 corpus

**Validation passed:** `results/hf-matched_length_none_20261117-2100.json` freezes
2,000 examples per class with exact joint word/character-count matching. Both marginal
length distributions have overlap 1 and KS 0; fixed held-out probes have accuracy/AUC
0.5 by construction. `results/hf-matched_validation_none_20261117-2101.json` confirms
4,000 unique source rows and unique text strings, balanced complete pairs, preserved
folds, valid hashes and repeatable loading. The reusable runner configuration is
`scripts/configs/p1_matched.json`.

P1 is complete. Necessary reference downloads were subsequently authorized and completed.
P2 and P3 detection-performance measurements have not been run.

## P2 numerical implementation checkpoint

**Validation failed; further experiment work stopped.**
The float64 toy comparison matches the pinned author analytical functions within
`1.3322676295501878e-15`. The first real passage's local statistic is
`-1.333719331815901`, versus the author function's `-1.3335509300231934` on float32
logits. Absolute difference `0.0001684017927077175` exceeds the fixed `0.0001` tolerance.
Token alignment passes. No tolerance, model or statistic was adjusted after failure.

Arithmetic precision is a possible explanation requiring a separately resumed diagnosis.
This is not evidence of a held-out detection-performance failure or a failed reproduction
of the paper's larger-model settings. Development scoring, threshold calibration and
the P2 performance gate remain unrun; P3 has not started.

Source: `results/hf-matched_fast_detect_gpt_author-validation_20261117-2120.json`.
Report: `docs/p2_report.md`. The protocol remains fail-closed with no accepted
author-conformance artifact.

## Resumed P2 numerical diagnosis

The maintainer authorized further diagnosis with a practical tolerance policy. The
original failed record remains unchanged. On 15 fixed sanity/length probes, repeated
forwards are bitwise identical. The same-logit, same-float64 local/author formula
comparison has maximum error `4.090061622719077e-12`, and the revised 15-case conformance
artifact passes. The old gap is fully reproduced on one captured tensor and is caused
by float32 statistic arithmetic; the first case's numerator error dominates.

Sources: `results/hf-matched_fast_detect_gpt_precision-diagnosis_20261117-2151.json`
and `results/hf-matched_fast_detect_gpt_author-validation_20261117-2152.json`.
No probe rank or fixed-cutoff decisions change. The full P2 experiment below measures
performance and precision impact using unchanged production64 and development-only calibration.

## P2 performance and practical precision impact

**P2 passed.** `results/hf-matched_fast_detect_gpt_clean_20261117-2155.json` records
800 development and 4,000 unchanged test rows. Test accuracy is 0.8715
[0.86075, 0.88125], operational AUC 0.94292375 [0.93552275, 0.94978225], FPR 0.148
and abstention 0.0005. Both preregistered lower bounds exceed chance. The high FPR
(296/2,000 human texts) remains a material scope limitation for actual accusations.

Author32 at either the production64 cutoff or its own development-only cutoff changes
zero hard predictions. Accuracy, FPR and abstention are identical. AUC differs by
0.00000175, paired 95% CI [-0.0000015, 0.0000055]; both counterfactual Gate verdicts pass,
with no materiality flag. Raw ranks do have 17 cross-class inversions, so numerical
identity must not be claimed. Maximum test raw-score difference is 0.0005519337.

`results/hf-matched_fast_detect_gpt_precision-validation_20261117-2159.json` verifies
saved score hashes, cohort identities, development/test/probe disjointness and both
precision decision branches without new inference or threshold fitting.

Use the frozen production64 cutoff `-0.3237347833091946` for later P3 conditions.
This is a calibrated small-surrogate result on the P1 common-support population,
with remaining genre/topic limits. Attack robustness and paper-model reproduction
are not established by this gate.
