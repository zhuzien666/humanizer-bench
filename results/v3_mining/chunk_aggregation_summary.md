# Chunk aggregation sensitivity

Frozen threshold0.5, strict `>`. Fractions show counts. Each accuracy/FPR is accompanied by abstention. Human controls are shared, not independent replications.

| Generator | Detector | Condition | Rule | Accuracy | Human FPR | AI recall | AUROC | Abstain | Agreement |
|---|---|---|---|---|---|---|---|---|---|
| qwen | fast_detect_gpt_fulltext_charmean | clean | first_chunk_only | 56/60 (0.9333) | 4/30 (0.1333) | 30/30 (1.0000) | 0.998889 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | fast_detect_gpt_fulltext_charmean | clean | char_weighted_mean | 56/60 (0.9333) | 4/30 (0.1333) | 30/30 (1.0000) | 0.996667 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | fast_detect_gpt_fulltext_charmean | clean | max_chunk | 52/60 (0.8667) | 8/30 (0.2667) | 30/30 (1.0000) | 0.998889 | 0/60 (0.0000) | 56/60 (0.9333) |
| qwen | fast_detect_gpt_fulltext_charmean | clean | min_chunk | 57/60 (0.9500) | 3/30 (0.1000) | 30/30 (1.0000) | 0.982222 | 0/60 (0.0000) | 59/60 (0.9833) |
| qwen | fast_detect_gpt_fulltext_charmean | sentence_merge | first_chunk_only | 52/60 (0.8667) | 4/30 (0.1333) | 26/30 (0.8667) | 0.921111 | 0/60 (0.0000) | 58/60 (0.9667) |
| qwen | fast_detect_gpt_fulltext_charmean | sentence_merge | char_weighted_mean | 54/60 (0.9000) | 4/30 (0.1333) | 28/30 (0.9333) | 0.933333 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | fast_detect_gpt_fulltext_charmean | sentence_merge | max_chunk | 51/60 (0.8500) | 8/30 (0.2667) | 29/30 (0.9667) | 0.932222 | 0/60 (0.0000) | 55/60 (0.9167) |
| qwen | fast_detect_gpt_fulltext_charmean | sentence_merge | min_chunk | 52/60 (0.8667) | 3/30 (0.1000) | 25/30 (0.8333) | 0.924444 | 0/60 (0.0000) | 56/60 (0.9333) |
| qwen | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | first_chunk_only | 56/60 (0.9333) | 4/30 (0.1333) | 30/30 (1.0000) | 0.997778 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | char_weighted_mean | 56/60 (0.9333) | 4/30 (0.1333) | 30/30 (1.0000) | 0.995556 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | max_chunk | 52/60 (0.8667) | 8/30 (0.2667) | 30/30 (1.0000) | 0.998889 | 0/60 (0.0000) | 56/60 (0.9333) |
| qwen | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | min_chunk | 57/60 (0.9500) | 3/30 (0.1000) | 30/30 (1.0000) | 0.978889 | 0/60 (0.0000) | 59/60 (0.9833) |
| qwen | hc3_roberta_fulltext_charmean | clean | first_chunk_only | 31/60 (0.5167) | 0/30 (0.0000) | 1/30 (0.0333) | 0.971111 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | clean | char_weighted_mean | 31/60 (0.5167) | 0/30 (0.0000) | 1/30 (0.0333) | 1.000000 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | clean | max_chunk | 57/60 (0.9500) | 0/30 (0.0000) | 27/30 (0.9000) | 1.000000 | 0/60 (0.0000) | 34/60 (0.5667) |
| qwen | hc3_roberta_fulltext_charmean | clean | min_chunk | 31/60 (0.5167) | 0/30 (0.0000) | 1/30 (0.0333) | 1.000000 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | sentence_merge | first_chunk_only | 30/60 (0.5000) | 0/30 (0.0000) | 0/30 (0.0000) | 0.843333 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | sentence_merge | char_weighted_mean | 30/60 (0.5000) | 0/30 (0.0000) | 0/30 (0.0000) | 0.988889 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | sentence_merge | max_chunk | 55/60 (0.9167) | 0/30 (0.0000) | 25/30 (0.8333) | 0.988889 | 0/60 (0.0000) | 35/60 (0.5833) |
| qwen | hc3_roberta_fulltext_charmean | sentence_merge | min_chunk | 30/60 (0.5000) | 0/30 (0.0000) | 0/30 (0.0000) | 0.973333 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | instruct_paraphrase | first_chunk_only | 32/60 (0.5333) | 0/30 (0.0000) | 2/30 (0.0667) | 0.957778 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | instruct_paraphrase | char_weighted_mean | 32/60 (0.5333) | 0/30 (0.0000) | 2/30 (0.0667) | 1.000000 | 0/60 (0.0000) | 60/60 (1.0000) |
| qwen | hc3_roberta_fulltext_charmean | instruct_paraphrase | max_chunk | 57/60 (0.9500) | 0/30 (0.0000) | 27/30 (0.9000) | 1.000000 | 0/60 (0.0000) | 35/60 (0.5833) |
| qwen | hc3_roberta_fulltext_charmean | instruct_paraphrase | min_chunk | 32/60 (0.5333) | 0/30 (0.0000) | 2/30 (0.0667) | 0.990000 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | fast_detect_gpt_fulltext_charmean | clean | first_chunk_only | 56/60 (0.9333) | 4/30 (0.1333) | 30/30 (1.0000) | 0.993333 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | fast_detect_gpt_fulltext_charmean | clean | char_weighted_mean | 56/60 (0.9333) | 4/30 (0.1333) | 30/30 (1.0000) | 0.993333 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | fast_detect_gpt_fulltext_charmean | clean | max_chunk | 52/60 (0.8667) | 8/30 (0.2667) | 30/30 (1.0000) | 0.994444 | 0/60 (0.0000) | 56/60 (0.9333) |
| mistral | fast_detect_gpt_fulltext_charmean | clean | min_chunk | 56/60 (0.9333) | 3/30 (0.1000) | 29/30 (0.9667) | 0.975556 | 0/60 (0.0000) | 58/60 (0.9667) |
| mistral | fast_detect_gpt_fulltext_charmean | sentence_merge | first_chunk_only | 51/60 (0.8500) | 4/30 (0.1333) | 25/30 (0.8333) | 0.926667 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | fast_detect_gpt_fulltext_charmean | sentence_merge | char_weighted_mean | 51/60 (0.8500) | 4/30 (0.1333) | 25/30 (0.8333) | 0.927778 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | fast_detect_gpt_fulltext_charmean | sentence_merge | max_chunk | 50/60 (0.8333) | 8/30 (0.2667) | 28/30 (0.9333) | 0.904444 | 1/60 (0.0167) | 53/60 (0.8833) |
| mistral | fast_detect_gpt_fulltext_charmean | sentence_merge | min_chunk | 46/60 (0.7667) | 3/30 (0.1000) | 19/30 (0.6333) | 0.894444 | 0/60 (0.0000) | 53/60 (0.8833) |
| mistral | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | first_chunk_only | 55/60 (0.9167) | 4/30 (0.1333) | 29/30 (0.9667) | 0.971111 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | char_weighted_mean | 55/60 (0.9167) | 4/30 (0.1333) | 29/30 (0.9667) | 0.971111 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | max_chunk | 52/60 (0.8667) | 8/30 (0.2667) | 30/30 (1.0000) | 0.962222 | 0/60 (0.0000) | 55/60 (0.9167) |
| mistral | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | min_chunk | 55/60 (0.9167) | 3/30 (0.1000) | 28/30 (0.9333) | 0.951111 | 0/60 (0.0000) | 58/60 (0.9667) |
| mistral | hc3_roberta_fulltext_charmean | clean | first_chunk_only | 44/60 (0.7333) | 0/30 (0.0000) | 14/30 (0.4667) | 0.987778 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | hc3_roberta_fulltext_charmean | clean | char_weighted_mean | 44/60 (0.7333) | 0/30 (0.0000) | 14/30 (0.4667) | 0.995556 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | hc3_roberta_fulltext_charmean | clean | max_chunk | 55/60 (0.9167) | 0/30 (0.0000) | 25/30 (0.8333) | 0.994444 | 0/60 (0.0000) | 49/60 (0.8167) |
| mistral | hc3_roberta_fulltext_charmean | clean | min_chunk | 43/60 (0.7167) | 0/30 (0.0000) | 13/30 (0.4333) | 0.956667 | 0/60 (0.0000) | 59/60 (0.9833) |
| mistral | hc3_roberta_fulltext_charmean | sentence_merge | first_chunk_only | 37/60 (0.6167) | 0/30 (0.0000) | 7/30 (0.2333) | 0.947778 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | hc3_roberta_fulltext_charmean | sentence_merge | char_weighted_mean | 37/60 (0.6167) | 0/30 (0.0000) | 7/30 (0.2333) | 0.981111 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | hc3_roberta_fulltext_charmean | sentence_merge | max_chunk | 47/60 (0.7833) | 0/30 (0.0000) | 17/30 (0.5667) | 0.982222 | 0/60 (0.0000) | 50/60 (0.8333) |
| mistral | hc3_roberta_fulltext_charmean | sentence_merge | min_chunk | 37/60 (0.6167) | 0/30 (0.0000) | 7/30 (0.2333) | 0.960000 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | hc3_roberta_fulltext_charmean | instruct_paraphrase | first_chunk_only | 42/60 (0.7000) | 0/30 (0.0000) | 12/30 (0.4000) | 0.945556 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | hc3_roberta_fulltext_charmean | instruct_paraphrase | char_weighted_mean | 42/60 (0.7000) | 0/30 (0.0000) | 12/30 (0.4000) | 0.988889 | 0/60 (0.0000) | 60/60 (1.0000) |
| mistral | hc3_roberta_fulltext_charmean | instruct_paraphrase | max_chunk | 54/60 (0.9000) | 0/30 (0.0000) | 24/30 (0.8000) | 0.990000 | 0/60 (0.0000) | 48/60 (0.8000) |
| mistral | hc3_roberta_fulltext_charmean | instruct_paraphrase | min_chunk | 41/60 (0.6833) | 0/30 (0.0000) | 11/30 (0.3667) | 0.922222 | 0/60 (0.0000) | 59/60 (0.9833) |

All Wilson intervals, bootstrap intervals and paired first-minus-fulltext contrasts are in `chunk_aggregation_sensitivity.json`. Chunk counts are tokenizer-specific.
