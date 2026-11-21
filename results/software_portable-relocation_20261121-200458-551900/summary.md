# Offline essay replay

All archived estimates and interval endpoints matched within the recorded tolerance.

90 unique source instances; 720 scores; 120 shared rewrites; 12 cells.

No new model inference. One fixed essay task; quality-limited rewrite controls.

| Generator | Detector | Condition | Accuracy | FPR (FP/humans) | Recall / TPR (TP/AI) | AUROC | Abstention (n/all) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| qwen | fast_detect_gpt_fulltext_charmean | clean | 0.9333 | 0.1333 (4/30) | 1.0000 (30/30) | 0.9967 | 0.0000 (0/60) |
| qwen | fast_detect_gpt_fulltext_charmean | sentence_merge | 0.9000 | 0.1333 (4/30) | 0.9333 (28/30) | 0.9333 | 0.0000 (0/60) |
| qwen | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | 0.9333 | 0.1333 (4/30) | 1.0000 (30/30) | 0.9956 | 0.0000 (0/60) |
| qwen | hc3_roberta_fulltext_charmean | clean | 0.5167 | 0.0000 (0/30) | 0.0333 (1/30) | 1.0000 | 0.0000 (0/60) |
| qwen | hc3_roberta_fulltext_charmean | sentence_merge | 0.5000 | 0.0000 (0/30) | 0.0000 (0/30) | 0.9889 | 0.0000 (0/60) |
| qwen | hc3_roberta_fulltext_charmean | instruct_paraphrase | 0.5333 | 0.0000 (0/30) | 0.0667 (2/30) | 1.0000 | 0.0000 (0/60) |
| mistral | fast_detect_gpt_fulltext_charmean | clean | 0.9333 | 0.1333 (4/30) | 1.0000 (30/30) | 0.9933 | 0.0000 (0/60) |
| mistral | fast_detect_gpt_fulltext_charmean | sentence_merge | 0.8500 | 0.1333 (4/30) | 0.8333 (25/30) | 0.9278 | 0.0000 (0/60) |
| mistral | fast_detect_gpt_fulltext_charmean | instruct_paraphrase | 0.9167 | 0.1333 (4/30) | 0.9667 (29/30) | 0.9711 | 0.0000 (0/60) |
| mistral | hc3_roberta_fulltext_charmean | clean | 0.7333 | 0.0000 (0/30) | 0.4667 (14/30) | 0.9956 | 0.0000 (0/60) |
| mistral | hc3_roberta_fulltext_charmean | sentence_merge | 0.6167 | 0.0000 (0/30) | 0.2333 (7/30) | 0.9811 | 0.0000 (0/60) |
| mistral | hc3_roberta_fulltext_charmean | instruct_paraphrase | 0.7000 | 0.0000 (0/30) | 0.4000 (12/30) | 0.9889 | 0.0000 (0/60) |

## Reading the table / 指标说明

- FPR (false-positive rate / 真人误报率): the share of human texts flagged as AI. 分母是真人文本数。
- Recall / TPR (AI识别率): the share of AI texts correctly flagged as AI. 分母是AI文本数。
- AUROC (排序表现): how well scores rank AI above human texts across cutoffs; it is not accuracy at the fixed cutoff. 衡量排序，不是当前阈值下的准确率。
- Accuracy (准确率): correct decisions divided by all texts. Both classes and their sizes affect it.
- Abstention (弃权率): score 0.5 means no evidence, not a 50% AI probability. 分数0.5表示无证据，不代表有 50% 概率是AI；不算作AI指控，仍保留在分母中。

## Counts from this run / 用本次真实计数举例

Example: `qwen` / `fast_detect_gpt_fulltext_charmean` / clean (first clean row in declared order).

- Of 30 human texts, 4 were falsely flagged as AI: FPR = 4/30 = 0.1333. 本组30 篇真人文本中有 4 篇被误判为 AI。
- Of 30 AI texts, 30 were detected: recall = 30/30 = 1.0000. 本组30 篇 AI 文本中识别出 30 篇。
- After `sentence_merge`, the same detector recognized 28/30 AI texts (recall 0.9333). 改写后识别出 28/30 篇AI文本。
- After `instruct_paraphrase`, the same detector recognized 30/30 AI texts (recall 1.0000). 改写后识别出 30/30 篇AI文本。

Counts come from saved labels and scores at the frozen threshold; they are not invented examples or counts rounded back from rates.
Human controls are reused across generators/conditions, not additional independent samples. Zero observed errors is not proof of zero population risk.
See the complete analysis JSON for Wilson and bootstrap uncertainty intervals and the source archives for provenance.
