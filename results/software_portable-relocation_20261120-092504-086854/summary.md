# Offline essay replay

All archived estimates and interval endpoints matched.

90 unique source instances; 720 scores; 120 shared rewrites; 12 cells.

No new model inference. One fixed essay task; quality-limited rewrite controls.

| Generator | Detector | Condition | Accuracy | FPR | TPR | AUROC | Abstention |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| qwen | fast_detect_gpt_fulltext_charmean | clean | 0.9333 | 0.1333 | 1.0000 | 0.9967 | 0.0000 |
| qwen | fast_detect_gpt_fulltext_charmean | sentence_merge | 0.9000 | 0.1333 | 0.9333 | 0.9333 | 0.0000 |
| qwen | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | 0.9333 | 0.1333 | 1.0000 | 0.9956 | 0.0000 |
| qwen | hc3_roberta_fulltext_charmean | clean | 0.5167 | 0.0000 | 0.0333 | 1.0000 | 0.0000 |
| qwen | hc3_roberta_fulltext_charmean | sentence_merge | 0.5000 | 0.0000 | 0.0000 | 0.9889 | 0.0000 |
| qwen | hc3_roberta_fulltext_charmean | instruct_paraphrase | 0.5333 | 0.0000 | 0.0667 | 1.0000 | 0.0000 |
| mistral | fast_detect_gpt_fulltext_charmean | clean | 0.9333 | 0.1333 | 1.0000 | 0.9933 | 0.0000 |
| mistral | fast_detect_gpt_fulltext_charmean | sentence_merge | 0.8500 | 0.1333 | 0.8333 | 0.9278 | 0.0000 |
| mistral | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | 0.9167 | 0.1333 | 0.9667 | 0.9711 | 0.0000 |
| mistral | hc3_roberta_fulltext_charmean | clean | 0.7333 | 0.0000 | 0.4667 | 0.9956 | 0.0000 |
| mistral | hc3_roberta_fulltext_charmean | sentence_merge | 0.6167 | 0.0000 | 0.2333 | 0.9811 | 0.0000 |
| mistral | hc3_roberta_fulltext_charmean | instruct_paraphrase | 0.7000 | 0.0000 | 0.4000 | 0.9889 | 0.0000 |
