# Batch 1–2 审阅摘要

本次研究分析仅重算已保存的分数与改写，无新增研究语料的生成、改写或检测推理。阈值保持0.5，使用严格 `>` 判定；没有改标签、筛样本、删除弱改写或按测试分数选择新方法。Batch 3 未启动。

## 验收与边界

- 核对 90 篇唯一原文、720 条评分、120 条改写；三组各30篇。两种生成器共享同一组真人，不作重复独立样本。
- 字符加权复算的最大分数误差 0，原分析指标与区间的最大误差 0。预测一致 720/720；弃权状态也全部一致。
- 开始前指纹记录中的 900 个既有文件逐字节未变。核心源码、现有归档及SHA清单均未修改。
- 项目完整测试 423 passed，新增离线性质测试 12 passed。按项目AGENTS要求完整测试包含既有模型组件的固定技术用例，确实会调用已有检测/改写模型，但不处理研究语料、不进入本次结果。分析脚本本身的模型导入/网络尝试均为0。
- 配对变化使用类分层 paired bootstrap，4000次、seed0。FPR/Recall 附Wilson95%区间。所有区间均为单题、逐项描述，不是多重检验校正后的结论。边界bootstrap区间不表示总体风险为零。

## WP1.1 截断敏感性

下表比较首块与全文。FPR为真人误报数/真人数，Recall为AI检出数/AI数。每格同时保留弃权。

|生成器|检测器|条件|首块FPR → 全文FPR|首块Recall → 全文Recall|首块AUROC → 全文AUROC|首块/全文弃权|
|---|---|---|---|---|---|---|
| qwen | Fast | clean | 4/30 → 4/30 | 30/30 → 30/30 | 0.998889 → 0.996667 | 0/60 / 0/60 |
| qwen | Fast | sentence_merge | 4/30 → 4/30 | 26/30 → 28/30 | 0.921111 → 0.933333 | 0/60 / 0/60 |
| qwen | Fast | instruct_paraphrase | 4/30 → 4/30 | 30/30 → 30/30 | 0.997778 → 0.995556 | 0/60 / 0/60 |
| qwen | HC3 | clean | 0/30 → 0/30 | 1/30 → 1/30 | 0.971111 → 1.000000 | 0/60 / 0/60 |
| qwen | HC3 | sentence_merge | 0/30 → 0/30 | 0/30 → 0/30 | 0.843333 → 0.988889 | 0/60 / 0/60 |
| qwen | HC3 | instruct_paraphrase | 0/30 → 0/30 | 2/30 → 2/30 | 0.957778 → 1.000000 | 0/60 / 0/60 |
| mistral | Fast | clean | 4/30 → 4/30 | 30/30 → 30/30 | 0.993333 → 0.993333 | 0/60 / 0/60 |
| mistral | Fast | sentence_merge | 4/30 → 4/30 | 25/30 → 25/30 | 0.926667 → 0.927778 | 0/60 / 0/60 |
| mistral | Fast | instruct_paraphrase | 4/30 → 4/30 | 29/30 → 29/30 | 0.971111 → 0.971111 | 0/60 / 0/60 |
| mistral | HC3 | clean | 0/30 → 0/30 | 14/30 → 14/30 | 0.987778 → 0.995556 | 0/60 / 0/60 |
| mistral | HC3 | sentence_merge | 0/30 → 0/30 | 7/30 → 7/30 | 0.947778 → 0.981111 | 0/60 / 0/60 |
| mistral | HC3 | instruct_paraphrase | 0/30 → 0/30 | 12/30 → 12/30 | 0.945556 → 0.988889 | 0/60 / 0/60 |

首块−全文的关键配对区间（百分点或AUROC差）

- qwen / Fast / sentence_merge / recall，差值 -6.6667，95% CI [-16.6667, 0.0000]。
- qwen / HC3 / clean / auc，差值 -0.0289，95% CI [-0.0733, -0.0022]。
- qwen / HC3 / sentence_merge / auc，差值 -0.1456，95% CI [-0.2611, -0.0522]。

其余完整四策略表见 `chunk_aggregation_summary.md`。首块模拟的是已归档的第一个≤512-token分块，不保证恰好512。这里只描述敏感性，不依据测试效果改选聚合器。分块位置中位数/IQR见主JSON，后续块并非独立作文样本。

## WP1.2 同题仍留下的表层差异

|特征|Human 中位数 [Q1,Q3]|Qwen 中位数 [Q1,Q3]|Mistral 中位数 [Q1,Q3]|
|---|---|---|---|
| word_count | 499.0000 [378.7500, 658.5000] | 547.5000 [511.0000, 576.2500] | 459.0000 [402.5000, 527.7500] |
| character_count | 2840.5000 [2165.0000, 3803.0000] | 3682.0000 [3378.0000, 3837.7500] | 2994.0000 [2653.7500, 3401.5000] |
| paragraph_count | 5.0000 [4.2500, 5.0000] | 7.0000 [7.0000, 7.0000] | 7.0000 [7.0000, 9.0000] |
| chunk_count_fast | 2.0000 [1.0000, 2.0000] | 2.0000 [2.0000, 2.0000] | 2.0000 [1.0000, 2.0000] |
| chunk_count_hc3 | 2.0000 [1.0000, 2.0000] | 2.0000 [2.0000, 2.0000] | 2.0000 [1.0000, 2.0000] |
| mean_sentence_words | 21.9427 [17.1780, 25.0767] | 22.2296 [21.1804, 23.2181] | 20.8831 [17.4900, 23.9123] |
| sentence_words_std | 10.0737 [7.3959, 11.9673] | 6.2915 [5.6259, 7.1771] | 7.7983 [6.8972, 10.7530] |
| sentence_words_cv | 0.4593 [0.3910, 0.5257] | 0.2931 [0.2507, 0.3212] | 0.3626 [0.3019, 0.6052] |
| markdown_emphasis_count | 0.0000 [0.0000, 0.0000] | 2.0000 [2.0000, 2.0000] | 0.0000 [0.0000, 0.0000] |
| heading_list_marker_count | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |
| quote_frequency_per_1000_chars | 2.0518 [0.7467, 3.5035] | 1.0839 [0.7166, 1.4916] | 0.6710 [0.0000, 2.2885] |
| dash_frequency_per_1000_chars | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.2755] | 0.0000 [0.0000, 0.0000] |
| type_token_ratio | 0.4490 [0.4327, 0.5040] | 0.4824 [0.4739, 0.4935] | 0.4779 [0.4358, 0.4903] |
| orthographic_anomaly_proxy_rate | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |
| all_caps_token_rate | 0.0000 [0.0000, 0.0010] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |
| punctuation_anomaly_rate | 0.0000 [0.0000, 0.0021] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |

全部组内Spearman与两两直方图重叠系数、特征精确定义见 `confounder_audit.json`。重叠系数依赖分箱，AI合并组相关可能混入生成器差异。以下不是因果效应。

- Human / fast_detect_gpt_fulltext_charmean，mean_sentence_words 与原分数的 Spearman ρ=-0.4269，n=30。
- Qwen / hc3_roberta_fulltext_charmean，word_count 与原分数的 Spearman ρ=0.7583，n=30。
- Mistral / hc3_roberta_fulltext_charmean，chunk_count_hc3 与原分数的 Spearman ρ=-0.7017，n=30。

Fast误判真人的逐篇剖面（分位点是各组经验分布的midrank百分位）

|source|row_id|词数|词数在Human/Qwen/Mistral组百分位|句长CV在Human/Qwen/Mistral组百分位|
|---|---|---|---|---|
|ASAP2:5380146|16|346|15.00 / 0.00 / 0.00|45.00 / 96.67 / 60.00|
|ASAP2:5030036|17|366|21.67 / 0.00 / 10.00|11.67 / 73.33 / 36.67|
|ASAP2:5348763|18|332|8.33 / 0.00 / 0.00|8.33 / 70.00 / 33.33|
|ASAP2:5420707|29|469|40.00 / 5.00 / 53.33|68.33 / 100.00 / 66.67|

这些误判真人并不统一呈现Qwen那样的长度与句长规律，不能简单归结为“像AI所以被误判”。字符拼写异常代理在三组中位数均为零，分辨力有限，而且会漏掉常见错拼并误伤专名；本次不据此判断实际拼写是否规范，也不声称误判存在显著的拼写机制。

## WP1.3 双向翻转与弱改写

|生成器|检测器|改写|TP→TP|TP→FN (Lost)|FN→TP (Recovered)|FN→FN|
|---|---|---|---|---|---|---|
| qwen | Fast | sentence_merge | 28 | 2 | 0 | 0 |
| qwen | Fast | instruct_paraphrase | 30 | 0 | 0 | 0 |
| qwen | HC3 | sentence_merge | 0 | 1 | 0 | 29 |
| qwen | HC3 | instruct_paraphrase | 1 | 0 | 1 | 28 |
| mistral | Fast | sentence_merge | 25 | 5 | 0 | 0 |
| mistral | Fast | instruct_paraphrase | 29 | 1 | 0 | 0 |
| mistral | HC3 | sentence_merge | 7 | 7 | 0 | 16 |
| mistral | HC3 | instruct_paraphrase | 10 | 4 | 2 | 14 |

各行分母30；所有转移比例及条件Lost/Recovered率的分子分母与Wilson区间在JSON中，配对净变化另附bootstrap区间。

|Qwen指令改写事后层|检测器|n|Δscore中位数|范围|Lost|Recovered|
|---|---|---|---|---|---|---|
| format_only | Fast | 20 | -0.000916 | [-0.0118, 0.0227] | 0/20 | 0/20 |
| non_format_edit | Fast | 10 | -0.013751 | [-0.0678, 0.0199] | 0/10 | 0/10 |
| format_only | HC3 | 20 | 0.007335 | [-0.0159, 0.7212] | 0/20 | 1/20 |
| non_format_edit | HC3 | 10 | -0.002409 | [-0.1871, 0.0120] | 0/10 | 0/10 |

这属于“事后诊断分层，非预注册疗效检验”。format_only 指移除字面量 `**` 后空白分词序列一致，不代表字节相同。非格式改写也不代表合格保义改写。

案例已导出 10 篇，含所需全部反向检出、按row_id选取的正向漏检、两种Qwen案例和全部Fast误判真人。见 `case_study_excerpts.md` 与 `transition_anatomy.json`。原文/改写哈希、分块原分数及加权总分可回到归档逐条核对。

## WP1.4 图表

- `figures/fig2_score_distributions.png` 与 `.pdf`，分数分布、冻结阈值与HC3-Qwen排序间隙。
- `figures/fig3_transitions_and_edit_intensity.png` 与 `.pdf`，Lost/Recovered与编辑强度。
- `figures/fig4_truncation_vs_fulltext.png` 与 `.pdf`，首块与全文FPR/Recall。
- PNG为300DPI，PDF为矢量图。各图输入/输出SHA-256见 `figure_manifest.json`，数据映射见 `figure_sources.json`。

## WP1.5 本地完成项与待验收项

- 本机 Darwin / Python 3.12.15 已实际执行离线wheel安装及 `python -I -S trial.py`。复算 630 个数值，最大差 0，离散状态完全一致。该复算不是新增模型推理，也不是新的外部用户试用。
- CI稿件放在 `.github/workflows/replay-ci.yml`（相对此目录），未写入仓库根`.github/`，遵守本次全部新增文件的目录限制。含Ubuntu/macOS与Python3.10/3.12四组合。没有推送或远端运行，不能宣称跨平台CI已绿灯。此项远端验收仍待维护者启用。
- 新候选增量包的JSON/MD脱敏扫描见 `verification/sanitization.json` 与 `verification/package_sanitization.json`。原历史演示包含既有本地路径，不在本次增量公开候选中，也未篡改原包以消除这些路径。

## 复算入口

在仓库根运行。前三项与检查器只需Python标准库及仓库本身的标准库指标代码，已以`-I -S`验证。

```sh
.venv/bin/python -I -S results/v3_mining/scripts/analyze_chunk_aggregation.py
.venv/bin/python -I -S results/v3_mining/scripts/audit_surface_confounders.py
.venv/bin/python -I -S results/v3_mining/scripts/extract_transition_cases.py
.venv/bin/python results/v3_mining/scripts/plot_diagnostic_figures.py
.venv/bin/python results/v3_mining/scripts/run_replay_check.py
.venv/bin/python results/v3_mining/scripts/check_public_sanitization.py results/v3_mining --output results/v3_mining/verification/sanitization.json
```

绘图需可用的Matplotlib与NumPy，实际版本记录在图表清单。本次复用已有本地绘图依赖，未下载模型、语料或新依赖。独立图表检查使用本机Poppler。脚本校验演示包与所有清单哈希，保留全部样本。

**下一步等待审阅确认。未创建或执行Batch 3新增推理任务。**
