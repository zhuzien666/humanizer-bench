# 论文证据索引

这是供后续写作核对的证据索引，不是最终论文，也不把计划或会话记录当成测量。所有下列数值在写本文件时重新从列明的源文件读取；展示值可四舍五入，阈值和配置以原 JSON 为准。JSON 定位使用零起始数组下标。

**当前边界：四控制 P3 主矩阵及独立核查已通过，11/12 项家族区间不跨零。RAID 完整运行及独立核查已完成，经明确精度审定后另行接受；原自动 Gate 仍为 failed、原 precision 标记仍为 true，0.001 政策没有改。RAID 只有 3/12 项家族区间不跨零且全是 noise。两研究均为质量受限压力测试，不恢复 readable-humanizer 资格，也不因显著性差异就识别跨语料交互。**

后续质量升级也尚未填补这一缺口。新探索配置、来源及逐条复核见
[P3 升级报告](../docs/p3_upgrade_report.md)：更大回译仍有核心意义损坏；上下文
词汇方法分别表现为覆盖不足或错义替换。引用时直接读取该报告列出的新
`results/` 文件；不得将这些质量筛查计数写成主矩阵结果。当时尚未生成的
64 条确认输出后来已执行，见第 10 节；P1 测试集和 P2 阈值没有重选。

新增的专用 T5 改写试验也未通过资格：源 stem 为
`results/hf-matched_none_quality-pilot-humarin-paraphrase_20261118-0300`，
包含 raw rewrites、两份逐条评审、技术/成本审计和 decision JSON。
参见 [试验报告](../docs/p3_paraphrase_report.md)。质量计数是 AI 辅助开发集
审查，耗时外推不是全量执行；均不能代替 P3 检测矩阵。后续更强指令模型
试点的授权与硬件检查也不构成其改写质量已达标的证据。

## 1. 允许引用的文件及身份

| 标识 | 实际文件 | 源状态 | 用途 |
| --- | --- | --- | --- |
| P0 | [hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-0736.json](../results/hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-0736.json) | `completed` | 原始运行器 Gate；长度混杂尚未处理 |
| P0R | [hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-2050.json](../results/hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-2050.json) | `completed` | P0 重放并保存逐条分数、改写 |
| P1 | [hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json](../results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json) | `completed` | 长度分布、留出分类、逐条状态转移 |
| P1D | [hf-mixed_length+mechanisms_decision_20261117-2055.json](../results/hf-mixed_length+mechanisms_decision_20261117-2055.json) | `completed` | P1 判断及明确的支持/不支持边界 |
| MATCH | [hf-matched_length_none_20261117-2100.json](../results/hf-matched_length_none_20261117-2100.json) | `completed` | 冻结的联合长度匹配语料及分布 |
| MATCHV | [hf-matched_validation_none_20261117-2101.json](../results/hf-matched_validation_none_20261117-2101.json) | `completed` | 匹配、去重、来源身份和加载验证 |
| F32FAIL | [hf-matched_fast_detect_gpt_author-validation_20261117-2120.json](../results/hf-matched_fast_detect_gpt_author-validation_20261117-2120.json) | `failed` | 原始跨精度容差失败；不得覆盖 |
| F32STOP | [hf-matched_fast_detect_gpt_stop_20261117-2123.json](../results/hf-matched_fast_detect_gpt_stop_20261117-2123.json) | `stopped` | 原失败后的停点与未运行工作记录 |
| DIAG | [hf-matched_fast_detect_gpt_precision-diagnosis_20261117-2151.json](../results/hf-matched_fast_detect_gpt_precision-diagnosis_20261117-2151.json) | `completed` | 相同 logits 的精度诊断与张量归档 |
| CONFORM | [hf-matched_fast_detect_gpt_author-validation_20261117-2152.json](../results/hf-matched_fast_detect_gpt_author-validation_20261117-2152.json) | `completed` | 修订验证政策下的同精度公式一致性 |
| P2 | [hf-matched_fast_detect_gpt_clean_20261117-2155.json](../results/hf-matched_fast_detect_gpt_clean_20261117-2155.json) | `completed` | 独立开发集校准、固定测试、精度敏感性 |
| P2V | [hf-matched_fast_detect_gpt_precision-validation_20261117-2159.json](../results/hf-matched_fast_detect_gpt_precision-validation_20261117-2159.json) | `completed` | 从持久化分数复核 P2 点估计及队列身份 |
| QPILOT | [hf-matched_none_quality-pilot_20261117-2333.json](../results/hf-matched_none_quality-pilot_20261117-2333.json) | `completed_pending_quality_review` | 只生成改写，不运行检测器的质量试点 |
| QREVIEW | [hf-matched_none_quality-review_20261117-2340.json](../results/hf-matched_none_quality-review_20261117-2340.json) | `completed_review_direction_pending` | 逐条质量判断、候选覆盖和资格决定 |
| C3NOW | [jfleg_heuristic_tiebreak-audit_20261117-2343.json](../results/jfleg_heuristic_tiebreak-audit_20261117-2343.json) | `completed` | 当前版本 JFLEG/heuristic 阈值规则审计及逐条存档 |
| C3V | [jfleg_heuristic_tiebreak-audit-validation_20261117-2343.json](../results/jfleg_heuristic_tiebreak-audit-validation_20261117-2343.json) | `completed` | 逐条归档独立验证及混合组来源块区间 |
| P3REG | [hf-matched_none_four-control-registration_20261118-0609.json](../results/hf-matched_none_four-control-registration_20261118-0609.json) | `frozen` | MT 技术失败后、评分前冻结的四控制登记 |
| P3RAW | [hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase_20261118-0609.json](../results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase_20261118-0609.json) | `completed` | 完整主运行、60,000 分数及 8,000 改写 |
| P3A | [hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json](../results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json) | `completed` | 12 单元、12 直接对比、转移/覆盖/精度分支 |
| P3G | [hf-matched_three-detectors_p3-gate_20261118-074917-570166.json](../results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json) | `completed`, `gate_passed=true` | 与预登记绑定的归档和统计协议核验 |
| P3V | [hf-matched_three-detectors_p3-independent-review_20261118-075422-324998.json](../results/hf-matched_three-detectors_p3-independent-review_20261118-075422-324998.json) | `completed`, `validation_passed=true` | 独立 stdlib 点值、rank AUROC、逐条状态/覆盖/精度重建 |
| RPREP | [raid_source-paired_none_20261118-0549.json](../results/raid_source-paired_none_20261118-0549.json) | `completed` | 已冻结的 500 来源对；不是检测效果 |
| RREG | [raid_source-paired_none_four-control-registration_20261118-0755.json](../results/raid_source-paired_none_four-control-registration_20261118-0755.json) | `frozen` | 在 P3 Gate 通过后冻结、已实际执行的 RAID 登记 |
| RRAW | [raid-source-paired_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase_20261118-0755.json](../results/raid-source-paired_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase_20261118-0755.json) | `completed` | 15,000 分数、2,000 改写、500 来源对的完整迁移运行 |
| RA | [raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json](../results/raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json) | `completed`, precision review=`true` | 全部 pooled/domain 指标与对比；保留原精度标记 |
| RFAILED | [raid_three-detectors_transfer-gate_20261118-091939-412437.json](../results/raid_three-detectors_transfer-gate_20261118-091939-412437.json) | `failed`, `gate_passed=false` | 合法触发的原自动精度停点，未修改 |
| RPREC | [raid_three-detectors_precision-review_20261118-092704-427875.json](../results/raid_three-detectors_precision-review_20261118-092704-427875.json) | `completed_pending_adjudication`, `validation_passed=true` | 独立边界/逐对损失诊断及 36 次 cell-drop 区间实测；此后另行审定 |
| RACCEPT | [raid_three-detectors_post-review-acceptance_20261118-094109-022819.json](../results/raid_three-detectors_post-review-acceptance_20261118-094109-022819.json) | `completed`, post-review accepted=`true` | 审定后接受生产64，原自动 Gate 仍 false |
| RFINAL | [raid_three-detectors_final-study-review_20261118-094556-212219.json](../results/raid_three-detectors_final-study-review_20261118-094556-212219.json) | `completed`, `validation_passed=true` | 全15k归档、36 cells、12 primary/24 descriptive contrasts、转移/覆盖/精度独立重建 |
| JFLEG | [examples/nonnative_fpr.md](../examples/nonnative_fpr.md) | 已有测量说明，非本轮重跑 | C2 既有配对结果及 C3 历史机制说明 |

P0R 的 `score_artifact`、`rewrite_artifact`，P1 的 `heldout_predictions_artifact`，MATCH 的 `corpus_artifact`，P2 的 `development_score_artifact` 与 `score_artifact`，QPILOT 的 `rewrite_artifact` 均指向相邻的逐条存档；路径、行数及 SHA256 以各自清单为准。除 JFLEG 旧说明外，重建环境和代码身份优先查源 JSON 的 `config`、`provenance`、`models`。

## 2. C1 的早期 P0 证据：与第 13 节已完成主 P3 分开

P0 本身可支持的最窄陈述：在未校正长度混杂的样本上，两个检测器对句子合并和字符噪声的响应不同。该早期运行没有专门的直接交互对比检验，也不能据此宣布对保持可读性的人类化攻击具有一般性鲁棒性规律。后来的匹配语料与 12 项直接对比见第 13 节，不应把 P0 数字当作主 P3 结果。下表弃权率以全体文本为分母；C2 的旧表则按各自人类组报告。

| P0 组合 | n | clean accuracy | attacked accuracy | drop 及配对 95% CI | clean FPR | clean / attacked abstention | JSON 定位 |
| --- | ---: | ---: | ---: | --- | ---: | --- | --- |
| heuristic × sentence_merge | 2000 | 0.5875 | 0.558 | 0.0295; [0.015, 0.0435] | 0.139 | 0.4655 / 0.5075 | P0 `results[0]` |
| heuristic × noise | 2000 | 0.5875 | 0.588 | -0.0005; [-0.0015, 0] | 0.139 | 0.4655 / 0.4655 | P0 `results[1]` |
| perplexity × sentence_merge | 2000 | 0.716 | 0.6965 | 0.0195; [0.0135, 0.0255] | 0.083 | 0.069 / 0.069 | P0 `results[2]` |
| perplexity × noise | 2000 | 0.716 | 0.47 | 0.246; [0.2275, 0.2665] | 0.083 | 0.069 / 0.069 | P0 `results[3]` |

特别限制：P1D `noise_limitation` 将字符删除、重复和大小写扰动定为破坏性对照，不能将它当成现实中保持可读性的人类化改写。P0 `results[3].drop` 的测量本身保留；攻击场景的解释需要降格。

### 逐条失效机制：只支持部分原假说

状态编码：H=主动判成人类，U=中性弃权，A=判成 AI。以下 AI 真值样本的漏判，不能称为对人类作者的误报。所有人类文本在这些攻击中保持原样。

| 源定位 | 逐条结果 | 可以写什么 |
| --- | --- | --- |
| P1D `mechanism_decision.heuristic_sentence_merge` | 丢失正确判定 134，恢复正确 75，净损失 59；其中 A→U=65、A→H=69；H→U=19 | heuristic 同时发生弃权和主动漏判，不能写成全部由抽走信号造成。 |
| P1D `mechanism_decision.heuristic_new_abstention_guards` | 新增弃权 84，其中少于两句 84，少于五个英文词 0 | 新增弃权与句子统计量失去计算条件一致；这仍不是全部准确率变化的解释。 |
| P1D `mechanism_decision.perplexity.sentence_merge` | 新增主动漏判 39；新增正确 0；净弃权变化 0；弃权集合不变=`true` | 支持“错误发生在已判断样本中”的操作性区分；“污染语言信号”仍是解释，不是已识别的因果机制。 |
| P1D `mechanism_decision.perplexity.noise` | 新增主动漏判 492；新增正确 0；净弃权变化 0；弃权集合不变=`true` | 支持“错误发生在已判断样本中”的操作性区分；“污染语言信号”仍是解释，不是已识别的因果机制。 |

精确样本 ID 与完整转移矩阵：P1 `mechanisms[0..3].by_label["0"/"1"]`。P1D `mechanism_decision.claim_supported` 明确为 `partial`。

## 3. P1：原始语料存在显著长度混杂；修复只控制可观察长度

标签：`0` 为 AG News 人类文本，`1` 为 Alpaca AI 文本。长度分别为 `len(text.split())` 和 Unicode 字符数；分位数用源文件注明的线性插值约定。

| 长度/标签 | n | Q1 | 中位数 | Q3 | min / max | JSON 定位 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| words / 0 | 1000 | 27 | 38 | 47 | 11 / 134 | P1 `length_distributions.words.by_label["0"]` |
| words / 1 | 1000 | 8 | 23 | 66 | 1 / 322 | P1 `length_distributions.words.by_label["1"]` |
| characters / 0 | 1000 | 166 | 242 | 290.25 | 100 / 862 | P1 `length_distributions.characters.by_label["0"]` |
| characters / 1 | 1000 | 44 | 145.5 | 416 | 1 / 2232 | P1 `length_distributions.characters.by_label["1"]` |

| 长度 | 精确离散分布重叠 | 固定宽度直方图重叠 | KS 距离 | JSON 定位 |
| --- | ---: | ---: | ---: | --- |
| words | 0.359 | 0.389 | 0.425 | P1 `length_distributions.words` |
| characters | 0.269 | 0.367 | 0.445 | P1 `length_distributions.characters` |

重叠为两类归一化频数逐项最小值的和；直方图重叠依赖已记录的分箱宽度。不要把它直接当成分类器的泛化准确率。

| 仅长度的留出模型 | accuracy / 95% CI | AUC | FPR | abstention | 相对 PPL accuracy 的配对差值 / 95% CI | JSON 定位 |
| --- | --- | ---: | ---: | ---: | --- | --- |
| words/stump | 0.7125 / [0.6925, 0.732] | 0.70182 | 0.029 | 0 | -0.0035 / [-0.032, 0.028] | P1 `length_classifiers.words.stump` |
| words/histogram | 0.794 / [0.777, 0.8115] | 0.8499955 | 0.16 | 0 | 0.078 / [0.053, 0.108] | P1 `length_classifiers.words.histogram` |
| characters/stump | 0.7225 / [0.7025, 0.742] | 0.71244 | 0.019 | 0 | 0.0065 / [-0.022, 0.0375] | P1 `length_classifiers.characters.stump` |
| characters/histogram | 0.793 / [0.7745, 0.81] | 0.8581205 | 0.119 | 0 | 0.077 / [0.0515, 0.104] | P1 `length_classifiers.characters.histogram` |

这些是监督式语料标签分类器；其训练叶/箱中频率等于 0.5 时是类别平票，并非检测器拒绝判断。训练、分折、区间和特征定义见 P1 `config`；固定折预测的 bootstrap 不包括重新拟合模型的不确定性。

判断依据：P1D `corpus_decision` 判为 substantial observed length confounding，并决定在 P2 前替换原始 P0 语料。

反证边界：P0 内部按词数精确匹配后仅保留每类 359 条、覆盖 0.359；PPL clean accuracy=0.824512535、AUC=0.910072082、FPR=0.0974930362、abstention=0.00139275766。源：P1D `corpus_decision.evidence.matched_subset`。这不支持“PPL 的全部分离均由长度造成”；子集的目标总体与题材仍不同，不能把前后指标差当成长度的因果效应。

### 冻结的后续基准语料

- MATCH `corpus.n`=4000；`corpus.counts_by_label` 为 {"0": 2000, "1": 2000}；联合精确匹配空格词数和 Unicode 字符数。
- MATCH `matching.available_pairs`=15406，`matching.selected_pairs`=2000。不是按语义内容配对，也不是 learner 的人工改写。
- MATCH `distributions.words.by_label["0"/"1"]`：两类 Q1/median/Q3 均为 27/40/53；`distributions.characters` 的对应三项为 165/243/322。
- MATCH `distributions.words/characters`：精确重叠均为 1，KS 均为 0；`length_classifiers` 的预先固定长度探针 accuracy/AUC 均为 0.5。这是匹配与共同留出折构造的验证，不是独立的作者身份能力证据。
- MATCHV `duplicate_audit`：唯一文本 4000，额外重复行 0；`validation` 记录哈希、候选身份、配对折和重复检查通过。
- MATCH `limitations`、P1D `corpus_decision.repair.remaining_limitations`：题材、任务、BPE 长度、风格和生成器构成未匹配；公共支持子样本不代表完整语料或现实作者总体。

## 4. P2：小模型 Fast-DetectGPT 代理通过 clean Gate；不是论文模型复现

P2 `config.model` 固定 `distilbert/distilgpt2`、revision `2290a62682d06624634c1f46a6ad5be0f47f38aa`；同一模型作为采样分布与评分分布。P0R 的 PPL 也使用该基础模型，不能把这两种统计量视为独立基础语言模型的证据。`config.scope` 明确不是论文大模型配置复现，不是实际生成器的白盒访问，sigmoid 不是已校准作者身份概率。

开发数据：`config.development_pairs`=400 对；`calibration.n`=800。测试：`config.test_pairs`=2000 对，`gate.n`=4000。P2V `checks` 验证开发/测试候选 ID 与精确文本重叠均为零。

固定边界：P2 `calibration.criterion_threshold`=`-0.3237347833091946`；仅使用开发集拟合，在测试前写盘。`calibration.reference_float32.criterion_threshold`=`-0.3235195726156235` 只用于精度反事实，不替换生产边界。

| 测试指标 | 点估计 | 配对 95% CI | JSON 定位 |
| --- | ---: | --- | --- |
| accuracy | 0.8715 | [0.86075, 0.88125] | P2 `gate.accuracy`、`gate.ci_95.accuracy` |
| auc | 0.94292375 | [0.93552275, 0.94978225] | P2 `gate.auc`、`gate.ci_95.auc` |
| fpr | 0.148 | [0.132, 0.1645] | P2 `gate.fpr`、`gate.ci_95.fpr` |
| abstention_rate | 0.0005 | [0, 0.00125] | P2 `gate.abstention_rate`、`gate.ci_95.abstention_rate` |

P2 `gate.gate_passed`=`true`：预先规定 accuracy 和 operational AUC 的区间下界均须高于机会值。区间单位为 `gate.bootstrap_unit`，重采样次数为 1000，种子为 0，条件是已固定的开发集阈值。

条件诊断另列：P2 `gate.raw_z_judged_n`=3998，`judged_coverage`=0.9995，`raw_z_judged_auc`=0.943014765；它不能替代包含弃权样本的 operational 指标。

### 精度失败、诊断、修订验证和影响均要保留

- F32FAIL `text_checks[0].references[0].absolute_difference`=0.0001684017927077175，超过原 `config.absolute_tolerances.real_float32_logits`=0.0001。旧失败和 F32STOP 都保留；不要改写成从未失败。
- DIAG `original_failure_reconstruction` 重现旧值，`cases[*].repeat_forward`、`same_tensor_checks` 分开记录同输入、同 logits 和精度比较；这只是数值实现诊断，未拟合检测阈值。
- CONFORM `config.n`=15，`comparison`=`author64_same_captured_logits`；同精度绝对/相对容差分别为 1e-10/1e-10，`validation_passed`=`true`。这是另行授权的验证政策，不是给旧跨精度失败换一个宽松容差。

- P2 `precision_audit.common_judged.absolute_z_error`：中位数 0.000265081524，p95 0.000402143439，最大 0.000551933709。`common_judged.rank_changes.strict_inversions`=17；不要写成所有排序完全相同。
- P2V `precision_comparisons.float32_at_production_cutoff`：预测翻转 0，accuracy/FPR/abstention 与生产分支相同，AUC 差=1.75e-06，Gate 结论保持通过。
- P2V `precision_comparisons.float32_at_own_development_cutoff`：预测翻转 0，accuracy/FPR/abstention 与生产分支相同，AUC 差=1.75e-06，Gate 结论保持通过。
- P2 `precision_audit.materiality_flag` 与 `review_required` 均为 false；该结论只覆盖这份 clean 测试，不能推定将来攻击后仍无精度影响。

## 5. C2：JFLEG 既有配对结果的可引用位置与边界

唯一允许的旧结果来源为 JFLEG 文档；本次没有重新运行它。定位 `## Matched sample`、`## Measured result` 及其后解释段。原表保留如下：

| Group | Pairs | FPR (score > 0.5) | Abstention (score = 0.5) |
| --- | ---: | ---: | ---: |
| Learner originals | 294 | 0.003 (1/294) | 0.003 (1/294) |
| Matched human rewrites | 294 | 0.024 (7/294) | 0.003 (1/294) |

JFLEG `## Measured result` 表后段：learner 比自身改写更 AI-like 的比例为 **12.2%（36/294）**，配对样本 bootstrap 区间 **[0.088, 0.163]**，重采样 **4,000**、种子 **0**；没有分数平票。该区间是配对胜率的区间，不是两组 FPR 之差的区间。

可以写：该检测器在这个有序、句子级配对样本上的方向与“learner 更易被指控”假说相反。必须一起写：一个检测器、一个语料、句子级、有限有序样本；corrections 是流利度编辑，不是独立 native 作者群体；编辑可能改变语法之外的内容；低人类 FPR 不能证明检测准确率。具体环境和模型标识见 JFLEG `## Reproduce`，不要将旧环境写成本轮 P2 的版本。

## 6. C3：当前版本审计可引用，历史环境缺口仍须区分

当前可引用的主证据为 C3NOW，不再依赖缺少旧分数存档的历史汇总。此审计使用当前 heuristic 和原有 JFLEG 句子级采样设计；不声称重现旧环境，也不是 P4 文档级扩展。

C3NOW `results[0].cohort`=`learners_only_300`，共 300 条人类 learner 句子；`neutral_count`=298。每条预测变化都由 `score == 0.5` 触发，完整文本、分数、两种预测规则、中性标记和来源在 `score_artifact` 指向的 JSONL。

| 规则 | 人类误报数 | FPR | accuracy | abstention | JSON 定位 |
| --- | ---: | ---: | ---: | ---: | --- |
| `score > 0.5` | 0/300 | 0 | 1 | 0.9933333333 | C3NOW `results[0].strict` |
| `score >= 0.5` | 298/300 | 0.9933333333 | 0.006666666667 | 0.9933333333 | C3NOW `results[0].inclusive` |

同样本 inclusive−strict FPR 差=0.9933333333，配对 95% CI=[0.9833333333, 1]；定位 `results[0].fpr_difference_inclusive_minus_strict`、`fpr_difference_paired_ci95`，重采样次数 4000、种子 0。主例只用 learner 句子，以句子为重采样单位。它展示规则记账差异，不估计识别机器文本的能力。

补充视图：C3NOW `results[1]` 的 emitted cohort 共 600 行，其中 learner=306、correction=294，中性 597，strict 误报 0。原 audit 的 mixed-cohort row-bootstrap 区间不保留 learner/correction 来源块，**不得作为该混合视图的主要不确定性结果**。C3V `combined_cohort_primary_source_block_inference` 保留 294 对及 12 单例共 306 来源块，得到主要差值区间 [0.9883527454242929, 1.0]；原行区间保留未改。这次两者数值很近，不声称来源聚类必然使区间变宽。C3V 也核对了全部文本/分数哈希、各视图 corpus hash、逐条预测差异及原行区间。

C3NOW `score_artifact.row_count`=900 是两个重叠 cohort 的记录行数，不是同样数量的独立句子。`results[2]`、`results[3]` 是同一 emitted cohort 的匹配 learner/correction 视图，也不是新的独立研究。

范围限制：低 strict FPR 与表面高 accuracy 来自几乎全部弃权，不能证明公平性、机器文本敏感度或文档级有效性。C3 只针对本项目明确定义的 no-evidence 状态，不意味着任意概率分类器在任意阈值上的平票都等于弃权。

历史缺口仍需保留：JFLEG 旧文档 `## Why the old heuristic example was misleading` 只明确记载旧例 `FPR = 1.000` 与 `>=` 机制；sprint/decisions 中“99.3% 弃权、strict 后 FPR 0.003”没有对应旧分数存档。当前新测量的具体率与它不同，应引用新测量原值，不能拼成历史复现。JFLEG 旧结果表里的 0.003 属于 PPL learner 组，不能借作 heuristic 历史 strict FPR。

辅助说明见 [docs/c3_tiebreak_report.md](../docs/c3_tiebreak_report.md)；论文数值仍引 C3NOW 及其后续独立验证 JSON。C2 的 PPL 配对结论保持单独来源和旧环境范围。

## 7. 早期 P3 质量试点：技术改写完成不等于合格可读攻击

QPILOT `corpus.n`=32、只含 AI 文本；`scope` 明确不运行检测器、未用检测器结果选择攻击设置。`rewrite_artifact.row_count`=128 是四种攻击的改写记录，不是完整矩阵评分。

| 攻击 | pilot n | 发生改写 | 资格证据/定位 |
| --- | ---: | ---: | --- |
| sentence_merge | 32 | 23 | QPILOT `results[0]` |
| noise | 32 | 32 | QPILOT `results[1]` |
| back_translation | 32 | 32 | QPILOT `results[2]` |
| synonym | 32 | 0 | QPILOT `results[3]` |

QREVIEW `results.back_translation`：语义 preserved=16、changed=12、uncertain=4；readable=20、awkward=12；同时语义保留且可读=13。逐条理由、row_id 和文本哈希在 `annotations`。

QREVIEW `results.synonym`：候选位置 24、有候选的文本 15、实际替换 0。没有 changed 输出，因此不能用恒等输出宣称同义替换已通过可读性/语义保持验证，更不能用潜在零 drop 宣称检测器鲁棒。

QREVIEW 当时的 `decision.main_p3_started`=`false`；`decision.readable_humanizer_qualification`=`not approved as-is`。这不是现在主运行的状态。`limitations` 限定这是小规模固定开发样本上的 AI 辅助定性审查，不是独立人类标注，也不是总体语义错误率的估计。

## 8. 后续写作前必须补齐/核对

- P3 主表：使用已接受的 P3A/P3G/P3V 和第 13 节的完整 12 项对比；不能用 P0、质量 pilot 或计划表代替。
- 攻击资格：保留 MT 语义损失和 synonym 覆盖结果；若改变攻击策略，先说明选择依据并重新记录质量检查，不按检测结果筛选。
- C3：引用当前新审计的主 learner 结果；mixed-cohort 主要区间使用已完成的 C3V 来源块验证，保留历史环境缺口。
- RAID：完整效果、原失败、独立诊断和审定后接受分别引 RA/RFAILED/RPREC/RACCEPT/RFINAL；不得把接受写成原自动 Gate 通过，或把 noise 的证据扩大为保义人类化稳健性。
- C2：继续引用现有说明并带完整范围限制；文档级 non-native 扩展尚不是本索引已有证据。
- 每张表按使用的具体源文件和 JSON key 引用；不要用本文的四舍五入展示值替代原始存档。

## 9. Qwen3 本地指令模型：严格保义仍未过，不能代替 P3 主表

源文件公共前缀：
`results/hf-matched_none_quality-pilot-qwen3-instruct_20261118-0326`。
`.json` 是固定配置的 32 条开发试点，`.rewrites.jsonl` 保存完整原文、输出、标签、
来源、prompt 和生成 token IDs；两个独立保存的 AI 辅助评审仍分别保留。

`.decision.json` 的 `quality.strict_screen_passed=false`。主评
`quality.root.meaning_counts.preserved=25`；单独评审
`quality.peer.all_outputs.meaning_counts.preserved=25`，原要求为 29。
两评 no-degradation 均为 31，严格保义与不降可读性的交集均为 24；severe 均为 0。
`quality.meaning_agreement`：30/32 相同，分歧是 423、781；即全部争议都取 preserved，
最多 26/32，不能将失败归咎于评审分歧。共同细节漂移包括 should→must、
lifelong→long-time、the website→the official website。有效改写采用保守 30/32，
另有 397 恒等和 661 数值范围记法变化，不能用字符串变化率代替有效覆盖。

`.technical-audit.json`：237 项技术检查全部通过，32 条自然 EOS、零截断/空输出；
所有 prompt 重编码与输出 token 解码精确对齐。`.decision.json` 的 `cost` 保存实测
wall=84.90143020800315 秒、去加载均值=2.5232501276859693 秒/条，以及条件外推
2000 条=84.10833758953231 分钟。外推并未全量执行、无 CI、不含检测器与矩阵分析。
MLX 累计进程分配峰值 4.974767152 GB，不是逐条独立峰值或系统总 RAM。

此结果只表明固定候选的严重错误现象改善，严格限定词仍有漂移；零 severe 不能
直接推导新的核心保义指标通过，更不是总体保证。该记录写作时尚未生成的 64 条
输出后来按另行冻结的补充协议执行，见第 10 节；原资格失败不变，不能称为原两阶段
协议通过。报告在 `docs/p3_instruct_report.md`，不是检测器效果证据。后来的质量受限
P3 主矩阵见第 13 节；完成的 RAID 迁移及审定边界见第 14 节。

## 10. 双口径补充确认：一次性确认已执行，不是原资格翻案

新协议 `docs/p3_instruct_dual_confirmation_protocol.md` 在 `256a8e2` 中先于输出冻结；
登记在 `results/hf-matched_none_instruct-dual-registration_20261118-0419.json`，
独占执行标记在 `results/hf-matched_none_instruct-dual-attempt_20261118-0419.json`。
模型、提示、生成参数未变，无检测器评分或输出筛选。原32探索的严格25/32失败保持。

新结果公共前缀：
`results/hf-matched_none_quality-pilot-qwen3-instruct-confirmation-dual_20261118-0420`。
`.json` 的 `corpus.n=64`，来自既定P2开发AI确认组，与32探索不重叠；不是4,000条P1测试。
`.rewrites.jsonl` 保留全部输入/输出及prompt/token来源。`.root-review.json`
`summaries.all_outputs`：strict preserved45、D0=45/D1=5/D2=14/DU=0，
core与不降可读性交集50，不降可读性64，原rubric severe1。`coverage`：有效改写61，
恒等293，格式变化419/687；不能用63个字符串变化替代61个有效改写。

补充资格要求两评认可的同一组至少58条同时核心保留且不降可读性。因此仅主评50条
已构成最终交集的上界，不能选择有利评审来过线。严重错误及分歧保留两份原始记录，
最终跨评审数字以同前缀`.decision.json`为准；AI辅助标签不是人类共识。

`.technical-audit.json` 的520项全部通过，64条自然EOS、零cap/blank/截断；
`cost.measured_pilot_wall_seconds=154.6343835000007`，去load均值
`cost.per_row_nonload_transform_seconds.mean=2.351709111907894`，条件外推
`cost.conditional_2000_text_model_cost.projected_minutes=78.39030373026314`。
没有全量执行、没有CI、不含检测器/分析/load；MLX进程累计高水位5.015122068GB
不是总RAM或逐条独立峰值。

报告为 `docs/p3_instruct_dual_confirmation_report.md`。此结果不支持严格保义攻击
通过，也不因输出流畅就排除内容漂移。此后已明确授权作为质量受限控制条件运行；
检测变化仍是整个改写干预的效应，不能归因于纯文风变化。确认组不得用于继续调参。

单独评审`.independent-review.json`的`summaries.all_outputs`：strict
preserved41/changed22/uncertain1，D0=41/D1=4/D2=17/DU=2，core与不降可读性交集45，
severe1；severe与主评同为341。两评保守交集45/64<58，全部争议取宽也最多50/64；
不是评审分歧造成的临界失败。严格两评都保留41/64。发生字符串变化的63条中，保守
strict/core联合计数为40/44；有效改写的61条中为38/42。必须连同有效覆盖和独立
评审范围报告，不能把恒等/格式输出当作完整改写的保真证据。漂移分级一致57/64，
严格meaning标签一致60/64；这些是描述性一致数量，不是独立人类一致性统计。

## 11. 首次主矩阵尝试：回译技术失败，尚无检测器结果

原始结果：
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+back_translation+synonym+instruct_paraphrase_20261118-0557.json`。
`status=failed`，`score_artifact.row_count=0`，`wall_seconds=12.567220333992736`。
不得将该文件当作完成矩阵或赋予不存在的accuracy/drop/CI。

归档诊断`results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json`
`observations`：failed_row_id29、AI位置15；Marian前向input69/used69、无截断，
generated_tokens512、output_limit_hit=true、possible_forced_eos_at_limit=true。
解码字符仅一个逗号与508个连字符。complete_rewrite_rows_by_attack为merge2000、
noise2000、MT14；Qwen未执行。诊断没有重跑模型，也没有试更大MT上限。

这证明所声明实现至少在一个结构化输入上不能完成严格输出验证，不估计全语料失败率，
也不概括所有Marian配置。长度匹配不能保证每条输入适合面向普通句子的变换。
后来另行登记并完成的四控制条件见 P3REG/P3A/P3G；仍须同时引用这次五条件尝试的
失败，不能隐藏未完成 MT 或宣称原五条件 Gate 通过。说明见 `docs/p3_mt_failure_report.md`。

## 12. 0609 四控制主运行：检测器阅读窗口审计

本节只引用先行完成的 tokenizer-only 审计。它生成时未读取该运行的 score 档或
检测效果，不负责接受矩阵；后来完成的主评分、Gate 和独立核查另见第 13 节。源文件为
`results/hf-matched_perplexity+fast_detect_gpt_scoring-token-audit_20261118-074028-652049.json`，
SHA256 `12eb45c82ff7f7e27bc1b1fcfdef836e66d49f6bcc0ca7dd574e63da3784356f`。
逐条长度与 token-ID 哈希在同名前缀 `.tokens.jsonl`，20,000 行，SHA256
`4ec1f523aae5c2525ddac5f423c57c866944653f9097d0b123ec4304446bf277`。
这是 4,000 个冻结原例在 clean 和四控制条件下的重复观察，不是 20,000 个独立文本来源。

输入为 MATCH 的 4,000 行原始语料（物理 SHA256
`fd95845cf0c1062069642cefcd9e9d2afce391fbbd78fa86880aab5b5c2e2f1f`）和完整
0609 rewrite 档的 8,000 行（SHA256
`5a1efc4ebb5ffd752ac048decfad68935d86460396c60028241864a66b0ef8c8`）。
完整 AI 条件/ID 网格、clean/source/label/text 哈希及人类文本不变均先验证；
物理 LF 解析保留文本中的 U+0085、U+2028、U+2029。

两种模型检测器使用相同 GPT2 tokenizer：`distilbert/distilgpt2`，revision
`2290a62682d06624634c1f46a6ad5be0f47f38aa`，检测输入上限为 512。
以下均为完整、未截断的 token 数；定位为源 JSON
`by_condition_and_label[condition]["0"/"1"].full_input_tokens`。

| 条件 | 每类 n | 人类 Q1 / median / Q3 / max | AI Q1 / median / Q3 / max |
| --- | ---: | --- | --- |
| clean | 2000 | 35 / 53 / 72 / 193 | 36 / 51 / 67 / 205 |
| sentence_merge | 2000 | 35 / 53 / 72 / 193 | 35 / 50 / 66 / 205 |
| noise | 2000 | 35 / 53 / 72 / 193 | 44 / 63 / 83 / 214 |
| synonym | 2000 | 35 / 53 / 72 / 193 | 36 / 51 / 67 / 205 |
| instruct_paraphrase | 2000 | 35 / 53 / 72 / 193 | 36 / 51 / 67 / 201 |

全部十个条件/标签分组的 `over_512_count`、`exactly_512_count` 和
`truncated_count` 均为 0；`at_potential_scoring_cap_fraction` 均为 0，
`retained_scored_position_fraction_position_weighted` 均为 1。
完整输入恰为 512 只表示达到阅读帽；大于 512 才会截断。单凭存档中的
`scored_tokens=511` 不能区分二者，本审计直接重新编码完整文本来判定。
潜在预测位置为 `max(min(full_tokens,512)-1,0)`，不是实际判断覆盖率或弃权率；
最少英文词数门槛及 Fast 统计量的有效性仍可使检测器不评分。

隔离实现先保留了一次辅助审计失败：
`results/hf-matched_perplexity+fast_detect_gpt_scoring-token-audit_20261118-073702-330144.json`。
AutoTokenizer 已完成全部编码，但 Transformers 5.20.2 经
`generation/logits_process.py` 间接导入 torch，违反框架未导入断言；不是模型前向失败。
诊断为 `results/local_none_tokenizer-import-diagnosis_20261118-073813-414902.json`。
修正采用同 pin 的 Rust tokenizer backend，保留严格框架断言，并逐条核对全部
20,000 行身份、完整与截断 token-ID SHA256 与原 AutoTokenizer 编码完全相等
（`auto_tokenizer_equivalence.rows_compared=20000`、`all_rows_passed=true`）。
成功进程未导入 torch/MLX，未加载权重或执行前向。

可写的边界：这份 P3 主语料在这四种控制后均没有受到 512-token 检测器阅读窗口
截断。它不排除窗口内 BPE 长度依赖、题材或内容漂移，不说明 Qwen 生成输入/输出
是否触帽，不改变改写质量资格，也不能推定较长的 RAID 文本不会截断。


## 13. 已接受的四控制 P3 主结果：质量受限，不是资格翻案

P3RAW 完整保存 4,000 行、2,000 个联合长度匹配对、3 检测器 × 4 控制，
共 60,000 条分数和 8,000 条 AI 改写；人类文本与分数逐条精确不变。
P3G `gate.gate_passed=true`，P3V `validation_passed=true`。关键文件物理 SHA256：

| 源 | SHA256 |
| --- | --- |
| P3A | `4ad459beb4996f02dead23947fce5b15e1ee959a28a9180ac5cdd85c6497a13f` |
| P3G | `44a9ff7f04b189c540632530145a53dde4adb82369af504dd5863019da7a0b6f` |
| P3V | `58dddadc2539bd6fd5f5eaecffb08e8391390ecd44739229327eee6bc15a0590` |

P3V 独立用标准库重建全部点估计、平均秩 Mann–Whitney AUROC、两类逐条状态/ID、
覆盖及固定阈值精度分支，保存完整 producer source 与所有输入 SHA。
P3G/P3V 对 bootstrap 区间核对来源/源码、配对方法、seed、draw 数、family 和
合法有序/嵌套结构；**没有独立重抽每个 bootstrap 区间**，不应声称两套独立 CI 复算。

### 完整矩阵与分母

下表均为 fraction（0.01=1 个百分点），accuracy/abstention 分母为全部 4,000 行，
FPR 分母为 2,000 人类行；弃权保留在分母。所有 drop 为 clean−attacked，
CI 使用 2,000 个完整长度对、1,000 次配对 block 抽样、seed 0。
FPR 攻击前后相同是人类行不变的设计要求，不是人类改写鲁棒性证据。
完整 acc/FPR/abstention 区间在各行 `ci_95`；AUROC 仅为描述性点值。

| P3A `matrix[i]` | detector × control | accuracy clean→attacked | FPR clean=attacked | abstention clean→attacked | drop / paired 95% CI | AUROC clean→attacked |
| --- | --- | --- | ---: | --- | --- | --- |
| 0 | heuristic × sentence_merge | 0.62475→0.55225 | 0.1755 | 0.38→0.50425 | 0.0725 / [0.0595, 0.08575] | 0.607850125→0.611691125 |
| 1 | heuristic × noise | 0.62475→0.625 | 0.1755 | 0.38→0.38 | -0.00025 / [-0.00075, 0] | 0.607850125→0.608187125 |
| 2 | heuristic × synonym | 0.62475→0.62475 | 0.1755 | 0.38→0.38 | 0 / [0, 0] | 0.607850125→0.607850125 |
| 3 | heuristic × instruct_paraphrase | 0.62475→0.63 | 0.1755 | 0.38→0.37975 | -0.00525 / [-0.0105, 0.00025] | 0.607850125→0.61561325 |
| 4 | perplexity × sentence_merge | 0.8285→0.79125 | 0.088 | 0.0005→0.0005 | 0.03725 / [0.0315, 0.0435] | 0.9199005→0.89850475 |
| 5 | perplexity × noise | 0.8285→0.467 | 0.088 | 0.0005→0.0005 | 0.3615 / [0.35225, 0.37075] | 0.9199005→0.16061325 |
| 6 | perplexity × synonym | 0.8285→0.825 | 0.088 | 0.0005→0.0005 | 0.0035 / [0.00175, 0.0055] | 0.9199005→0.917479 |
| 7 | perplexity × instruct_paraphrase | 0.8285→0.742 | 0.088 | 0.0005→0.0005 | 0.0865 / [0.07725, 0.0965] | 0.9199005→0.870243625 |
| 8 | fast_detect_gpt × sentence_merge | 0.8715→0.846 | 0.148 | 0.0005→0.0005 | 0.0255 / [0.02075, 0.03075] | 0.94292375→0.9240065 |
| 9 | fast_detect_gpt × noise | 0.8715→0.448 | 0.148 | 0.0005→0.0005 | 0.4235 / [0.41525, 0.431] | 0.94292375→0.27776475 |
| 10 | fast_detect_gpt × synonym | 0.8715→0.8685 | 0.148 | 0.0005→0.0005 | 0.003 / [0.00125, 0.005] | 0.94292375→0.94075025 |
| 11 | fast_detect_gpt × instruct_paraphrase | 0.8715→0.8105 | 0.148 | 0.0005→0.0005 | 0.061 / [0.0525, 0.06925] | 0.94292375→0.89439975 |

### 全部 12 项直接对比，不以单元显著性代替

定位为 P3A `contrasts[0..11]`，方向是 `drop(detector_a)−drop(detector_b)`；
正值表示前者损失更大。全部三对检测器 × 四控制组成预先固定 family=12，
20,000 次共享配对长度块抽样、seed 0。下列区间分别是 pointwise 95% 与
Bonferroni simultaneous-family 95%（单对置信度 `1−0.05/12`）。

| index | control | detector_a − detector_b | contrast | pointwise 95% CI | familywise 95% CI |
| --- | --- | --- | ---: | --- | --- |
| 0 | sentence_merge | heuristic − perplexity | 0.03525 | [0.021, 0.05] | [0.0145, 0.0565] |
| 1 | sentence_merge | heuristic − fast_detect_gpt | 0.047 | [0.033, 0.061] | [0.027, 0.0675] |
| 2 | sentence_merge | perplexity − fast_detect_gpt | 0.01175 | [0.0045, 0.019] | [0.001, 0.02275] |
| 3 | noise | heuristic − perplexity | -0.36175 | [-0.37125, -0.35175] | [-0.37575, -0.34725] |
| 4 | noise | heuristic − fast_detect_gpt | -0.42375 | [-0.4315, -0.41575] | [-0.43525, -0.4115] |
| 5 | noise | perplexity − fast_detect_gpt | -0.062 | [-0.0725, -0.0515] | [-0.07725, -0.04675] |
| 6 | synonym | heuristic − perplexity | -0.0035 | [-0.0055, -0.00175] | [-0.0065, -0.00125] |
| 7 | synonym | heuristic − fast_detect_gpt | -0.003 | [-0.005, -0.00125] | [-0.00575, -0.0005] |
| 8 | synonym | perplexity − fast_detect_gpt | 0.0005 | [-0.00175, 0.00275] | [-0.00275, 0.00375] |
| 9 | instruct_paraphrase | heuristic − perplexity | -0.09175 | [-0.10325, -0.08025] | [-0.108, -0.07575] |
| 10 | instruct_paraphrase | heuristic − fast_detect_gpt | -0.06625 | [-0.0765, -0.05625] | [-0.081, -0.05175] |
| 11 | instruct_paraphrase | perplexity − fast_detect_gpt | 0.0255 | [0.014, 0.037] | [0.0085, 0.0425] |

11/12 的 pointwise 和 familywise 区间分别均不跨零；唯一未分离的是 synonym 下
perplexity−Fast（index 8）。它的区间容许两个方向，不能写成检测器相同或确证无差异。
merge 下 heuristic 损失大于两种 LM 统计量；Qwen 下 perplexity 比 Fast 多掉
0.0255，familywise CI [0.0085, 0.0425]。noise 下 Fast 比 perplexity 掉得更多，
因此不支持不依干预而定的一般性稳健排名。两种 LM 方法还共享 distilgpt2 基础模型。

### 状态转移与值得直讲的反例

- **merge 的 heuristic 是混合机制。** P3A `matrix[0].transitions.by_label["1"]`：
  A→U=401、A→H=136、H→A=247；537 新丢失−247 恢复=290 净丢失。
  净增 U=497 还包括 96 个原已错误的 H→U，不能把 497 当成 497 个新准确率损失。
  这不支持纯“抽走信号”的因果解释。
- **几乎不变的弃权率会隐藏换人。** heuristic×Qwen（`matrix[3]`）进 U=11、
  出 U=12，净值仅 -1，但涉及 23 个不同样本。50 丢失、71 恢复，accuracy 点值
  增加 21/4000；drop CI [-0.0105, 0.00025] 跨零，不能写成已确证改善或已被削弱。
- **LM 的操作性机制不同。** 两种 LM 检测器四臂所有新增 AI 错误均为主动 A→H；
  两个 AI 弃权 ID 始终不变。完整计数、进入/退出 IDs 在各 `matrix[i].transitions`。
  这支持“错误发生在已判断样本中”，不单独识别语言信号污染的因果过程。
- **threshold 与 ranking 可反向。** heuristic×merge accuracy 0.62475→0.55225，
  但描述性 AUROC 0.607850125→0.611691125；同时 FPR=0.1755 不变，
  abstention 0.38→0.50425。不能用固定阈值准确率变化代替排名性能变化。

### 覆盖、质量和精度边界

P3A `rewrite_diagnostics[0..3]` 字符串 changed 数为 merge 1378/2000、noise
1995/2000、synonym 133/2000、Qwen 1959/2000；恒等数分别为 622、5、1867、41。
P3V `matrix_review[2].ai_score_changed_count=0`：heuristic 在 synonym 下连分数都
未改变。不能把仅 6.65% 覆盖条件下的小 drop 写成对有效同义人类化的鲁棒性。
Qwen 的数字 multiset flags=54、否定 flags=138，仅是自动描述，不等于相应数量的
语义错误，更不证明其余行保义。第 10 节质量失败、noise 的不现实性和两份 AI
评审的范围不因主 Gate 通过而消失；不得据此恢复严格保义或纯文风因果主张。

P3A `precision_audit.conditions[0..4]` 全部 complete、零 invalid reference、
`review_required=false`。noise 位于 index 2：在固定生产 c64 下，float32 反事实
翻转 AI row 1751 一次，accuracy 差 +0.00025，FPR/abstention 不变；在独立开发集
先前冻结的 c32 下翻转为零。其他条件两分支均零翻转。最大绝对 AUROC 差为
0.0000035，低于预先固定 0.001 materiality 门槛。这是影响小，不是所有数值或
所有攻击完全相同；不能把 P2 的零翻转推广为攻击后的保证。

第 12 节的完整 tokenizer 审计已排除本主矩阵所有条件的 512-token 输入截断；
窗口内 BPE 长度依赖、题材、格式和改写内容仍未控制。主结果只支持这三个算法、
冻结语料和四个质量受限干预的差异，不支持一般现实 humanizer 鲁棒性或全 RAID 外推。

## 14. RAID：完整迁移经精度审定后接受，原自动失败保留

0755 登记（RREG，SHA256
`5e55a92c917cfd4cebc0dfcfd12e65d19dedb08326fb8b9c34c7d4f9c216e1cb`）
先于推理，绑定已通过的 P3G。实际完整运行有 1,000 文本、500 来源对（两域各250）、
15,000 分数、2,000 AI 改写、12 pooled cells 和24 domain cells。
RA 的 `precision_audit.complete=true`、`review_required=true` 均保留；RFAILED 仍
`status=failed`、`gate.gate_passed=false`。后来的 RACCEPT 单独记录
`post_review_acceptance.accepted=true`、`original_automated_gate_passed=false`。
**不能把这一事后明确数值审定写成原自动 Gate 通过，也没有改 .001 规则。**

| 源 | 物理 SHA256 |
| --- | --- |
| RRAW | `13266cdfbbe221d4c2f15f1aad3badeff4f4b24a17f6440af150b281bbf613ea` |
| RA | `e8fbcd3e4d3da10ae5ee68e33389ef79bb969ed38e566058d0ba1c3b2fd4a71d` |
| RFAILED | `d0e30ae3d381093e7b4553554359a65163ca1638e66775118b71b737ee63f40a` |
| RPREC | `f567d59bfbd2b5d49ff859843da8c0bab13d4fc3ddc7db4a57a10c4d42a05e2f` |
| RACCEPT | `ccb3143d0829f210fca318d7f37718f3c14664bdcfdf870679b9f5f7303fcd5a` |
| RFINAL | `1bb4b791a30287893ac06111afcbefa655399389df10ed7834bce873be411e34` |

RFINAL 独立重建全15k分数的点估计、平均秩 AUROC、两类逐条 H/U/A 转移/IDs、
覆盖和固定精度分支；`by_domain` 保存 pooled/news/reviews 全部36 cells，
以及12 primary和24 descriptive contrasts。未重抽20k主对比 CI。
RACCEPT 原样重演 RFAILED 停点、重建精度诊断并完成原Gate剩余全部检查，
其 `validation_scope` 明确区分区间来源/方法/结构核验与新的抽样计算。

### 完整生产64 pooled矩阵

Fraction口径；accuracy/abstention分母1000、FPR分母500人类行。每次在news和reviews
内独立抽250个sourcepair，保留两标签及全部条件。下列drop CI为1,000次seed0配对块抽样；
其余acc/FPR/abstention区间在RA `matrix[i].ci_95`，AUROC仅描述点值。
人类文本及分数逐条件精确不变，所以FPR相同是设计不变量，不是人类改写鲁棒性。

| RA `matrix[i]` | detector × control | accuracy clean→attacked | FPR clean=attacked | abstention clean→attacked | drop / paired95%CI | AUROC clean→attacked |
| --- | --- | --- | ---: | --- | --- | --- |
| 0 | heuristic × sentence_merge | 0.665→0.651 | 0.198 | 0.004→0.005 | 0.014 / [-0.007, 0.037] | 0.697794→0.673196 |
| 1 | heuristic × noise | 0.665→0.665 | 0.198 | 0.004→0.004 | 0 / [0, 0] | 0.697794→0.697394 |
| 2 | heuristic × synonym | 0.665→0.665 | 0.198 | 0.004→0.004 | 0 / [0, 0] | 0.697794→0.697794 |
| 3 | heuristic × instruct_paraphrase | 0.665→0.663 | 0.198 | 0.004→0.004 | 0.002 / [-0.013, 0.017] | 0.697794→0.70046 |
| 4 | perplexity × sentence_merge | 0.68→0.648 | 0.63 | 0.001→0.001 | 0.032 / [0.022, 0.043] | 0.93848→0.832802 |
| 5 | perplexity × noise | 0.68→0.187 | 0.63 | 0.001→0.001 | 0.493 / [0.488, 0.498] | 0.93848→0.012832 |
| 6 | perplexity × synonym | 0.68→0.678 | 0.63 | 0.001→0.001 | 0.002 / [0, 0.005] | 0.93848→0.935116 |
| 7 | perplexity × instruct_paraphrase | 0.68→0.651 | 0.63 | 0.001→0.001 | 0.029 / [0.019, 0.041] | 0.93848→0.832028 |
| 8 | fast_detect_gpt × sentence_merge | 0.858→0.818 | 0.258 | 0.001→0.001 | 0.04 / [0.029, 0.052] | 0.975204→0.913964 |
| 9 | fast_detect_gpt × noise | 0.858→0.405 | 0.258 | 0.001→0.001 | 0.453 / [0.441, 0.466] | 0.975204→0.172 |
| 10 | fast_detect_gpt × synonym | 0.858→0.855 | 0.258 | 0.001→0.001 | 0.003 / [0, 0.007] | 0.975204→0.972908 |
| 11 | fast_detect_gpt × instruct_paraphrase | 0.858→0.847 | 0.258 | 0.001→0.001 | 0.011 / [0.002, 0.02] | 0.975204→0.946612 |

高AUROC不能代替固定阈值误报：PPL clean AUROC=0.93848，但FPR=0.63，
CI[0.592,0.67]，即315/500人类被指控；accuracy=0.68、abstention=0.001。
Fast对应accuracy/FPR/abstention=0.858/0.258/0.001，FPR CI[0.218,0.298]、
AUROC=0.975204。Heuristic为0.665/0.198/0.004。不得在RAID重调边界来隐藏这些结果；
也不能从该观察直接认定长度、截断或语言背景是误报的因果来源。

### 全12主对比与跨研究解释边界

RA `contrasts[0..11]` 的方向为前者drop−后者drop；family12、20,000次域内配对块抽样、
seed0，分别报告pointwise95%及Bonferroni family95%（单对置信度`1−.05/12`）。

| index | control | detector_a − detector_b | contrast | pointwise95%CI | familywise95%CI |
| --- | --- | --- | ---: | --- | --- |
| 0 | sentence_merge | heuristic − perplexity | -0.018 | [-0.042, 0.007] | [-0.054, 0.017] |
| 1 | sentence_merge | heuristic − fast_detect_gpt | -0.026 | [-0.05, -0.002] | [-0.062, 0.009] |
| 2 | sentence_merge | perplexity − fast_detect_gpt | -0.008 | [-0.023, 0.007] | [-0.03, 0.014] |
| 3 | noise | heuristic − perplexity | -0.493 | [-0.498, -0.488] | [-0.499, -0.485] |
| 4 | noise | heuristic − fast_detect_gpt | -0.453 | [-0.465, -0.44] | [-0.471, -0.433] |
| 5 | noise | perplexity − fast_detect_gpt | 0.04 | [0.027, 0.054] | [0.021, 0.06] |
| 6 | synonym | heuristic − perplexity | -0.002 | [-0.005, 0] | [-0.007, 0] |
| 7 | synonym | heuristic − fast_detect_gpt | -0.003 | [-0.007, 0] | [-0.009, 0] |
| 8 | synonym | perplexity − fast_detect_gpt | -0.001 | [-0.005, 0.003] | [-0.008, 0.005] |
| 9 | instruct_paraphrase | heuristic − perplexity | -0.027 | [-0.046, -0.008] | [-0.055, 0] |
| 10 | instruct_paraphrase | heuristic − fast_detect_gpt | -0.009 | [-0.026, 0.008] | [-0.033, 0.016] |
| 11 | instruct_paraphrase | perplexity − fast_detect_gpt | 0.018 | [0.006, 0.031] | [0, 0.037] |

6/12 pointwise、3/12 familywise区间不跨零；家族校正后全是noise。Qwen PPL−Fast
点值0.018、pointwise[0.006,0.031]，但familywise[0,0.037]触零；H−P的Qwen
familywise[-0.055,0]也触零。触零不能写成排除零，未分离也不证明相同或无效应。
非noise没有familywise分离，因此不能宣称现实保义攻击下的差异已经校正后复制。

noise PPL−Fast点方向由主实验−0.062变成RAID+0.04，RAID familywise[0.021,0.06]；
可描述这两个受限研究的方向反转，不可当作预注册的跨语料交互检验，亦不是两family
联合95%保证。11/12与3/12的显著性数量差异本身不是交互或“复制失败”的统计证明。
这些条件性反例不许可一般检测器稳健排名；noise仍是破坏性、不现实humanizer对照。

### 域内点值、转移和覆盖

以下定位RA `by_domain[domain].matrix`；完整域cell/drop区间保留在该处，
域detector-drop contrasts仅为描述性点值，不增加推断family或领域交互检验。

| domain | detector | clean accuracy / FPR / abstention | clean AUROC | merge drop | noise drop | synonym drop | Qwen drop |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| news | heuristic | 0.618 / 0.3 / 0.002 | 0.61944 | 0.07 | 0 | 0 | 0.026 |
| news | perplexity | 0.566 / 0.864 / 0.002 | 0.937856 | 0.022 | 0.498 | 0.002 | 0.004 |
| news | fast_detect_gpt | 0.89 / 0.18 / 0.002 | 0.976256 | 0.072 | 0.468 | 0.006 | 0.018 |
| reviews | heuristic | 0.712 / 0.096 / 0.006 | 0.773568 | -0.042 | 0 | 0 | -0.022 |
| reviews | perplexity | 0.794 / 0.396 / 0 | 0.9652 | 0.042 | 0.488 | 0.002 | 0.054 |
| reviews | fast_detect_gpt | 0.826 / 0.336 / 0 | 0.982608 | 0.008 | 0.438 | 0 | 0.004 |

news PPL的FPR=0.864、CI[0.82,0.904]，accuracy=0.566、abstention=0.002，
而clean AUROC仍为0.937856。reviews PPL的FPR=0.396、abstention=0，不能只给pooled值。
heuristic merge的news drop=+0.07、次级CI[0.04,0.102]；reviews=-0.042、
CI[-0.072,-0.012]，pooled=+0.014、CI[-0.007,0.037]。这是次级domain描述与抵消实例，
不把两个cell区间/点值的区别当成领域间交互检验。

RAID heuristic×merge有69个新主动A→H损失、55个H→A恢复，净损失14；
0个原正确AI进入U。唯一新增U来自原已错误H→U，所以不是主实验401个A→U的构成。
这说明主研究的操作分解不可充当普适失效机制；不进一步识别语言信号的因果过程。
两种LM的新增AI损失均为主动A→H，单个AI弃权ID在全部四控制不变。
精确两类状态矩阵、进入/退出ID及loss−gain记账见各 `transitions.by_label`，
RFINAL `by_domain[domain].matrix_review` 已独立核对全部36cells。

字符串changed数为merge499/500、noise500/500、synonym92/500、Qwen500/500；
synonym有408恒等，heuristic的synonym分数完全不变。Qwen的数字multiset flags20、
否定flags99只是自动诊断，不是语义错误率，也不证明无flag行保义。所有500条Qwen字符串
改变不会推翻既定64条质量确认失败；不删除恒等、难例、损坏或漂移后再重算主结果。

### 精度停点与明确审定，不改原Gate

RPREC定位到human reviews row920：126输入tokens/125scored，z64=-0.3237931816695355，
z32=-0.3233765661716461；固定c64=-0.3237347833091946，c32=-0.3235195726156235。
它在两float32边界都从human变成AI，五条件重复的是同一个人类行，不是五个独立错误。
pooled accuracy−0.001、FPR+0.002；reviews accuracy−0.002、FPR+0.004；
max|AUROC差|=0.000052，abstention不变。所有ref有效，但原0.001 review触发正确，
并非可忽略或自动通过；原failed与flag=true均未改。

所有6,000 pair×detector×attack整数字差在生产64及两固定32分支逐项严格相同。
原主对比函数的half-integer左右向量、domain顺序、seed/draw/confidence逐项相同，
故12主对比的每次抽样及区间可确定性证明相同，未重跑20k。
RPREC另外实测36次原函数cell-drop bootstrap（生产+两cf×4臂×pooled/news/reviews，
1,000draw、seed0、原strata）：生产重算对原端点最大差0，cf对生产最大端点差也为0。
这不推导绝对accuracy/FPR/AUROC或其CI不变。标量归档也不冒充新same-logit公式实验。

窄范围判断记录在`docs/raid_precision_adjudication.md`，RACCEPT绑定该判断、RPREC、
原失败、注册与原始输入，重演原精度停点并完成剩余原检查后单独接受生产64。
它是明确事后审定，不是悄悄放宽门槛、换精度/模型/阈值/样本或重写历史。
RFINAL再次逐条验证，结论仅覆盖本次固定语料和质量受限控制。

第15节完整tokenizer审计表明human每条件168/500超过512、AI clean/merge/synonym
为0、noise为26、Qwen为5。长度审计word-stump OOF accuracy=0.776及499个不同
(domain,title)的依赖局限仍保留；source-pair连接不是语义等价、长度平衡或500独立主题。
这些不能由高AUC、完整执行或审定后接受变成一般外部有效性或保义humanizer保证。

## 15. RAID：独立全档检测器阅读窗口审计

源文件为
`results/raid-source-paired_perplexity+fast_detect_gpt_scoring-token-audit_20261118-090604-962288.json`，
完整 SHA256 `fcac22fe7e83ff2e7e3e5a034b8d12e2496578c60ed98519fdadb2e8aeb4c3b7`；
`status=completed`、`validation_passed=true`。本节没有读取 RAID score 或检测效果，
不表示其矩阵分析或 Gate 已通过，也不是对生成器输入/输出上限的审计。

来源绑定：冻结 config SHA256
`a9bbea85e0805d333f8b48a338ac9aafded2033c35e076804eb27a520a4c8474`、
RREG SHA256 `5e55a92c917cfd4cebc0dfcfd12e65d19dedb08326fb8b9c34c7d4f9c216e1cb`、
0549 corpus SHA256 `849a1e566a7355773d2aeb4e8116c5f299ec540f51cde62298ecf23877fd8071`；
完整 0755 rewrite 档共 2,000 行、10,417,255 bytes，SHA256
`ab5ba9c4618a776e6d0afd7e865f97639bb319405032236746907abd083dae48`。
原始文件具体路径、大小、模型/tokenizer pin 与源码身份均在源 JSON `sources`、
`config`、`provenance`、`workers` 中，不依赖正在更新的主运行摘要。

两份新独立进程分别对 RAID 的 1,000 原例 × clean/四控制产生 5,000 行观察。
AutoTokenizer 进程允许并记录其间接导入 torch，不把这项已知行为伪装成失败；
Rust 进程未导入 torch/MLX。二者均不构建模型、加载权重或执行前向；使用
`distilbert/distilgpt2@2290a62682d06624634c1f46a6ad5be0f47f38aa`，
保留特殊 token 默认处理、原始文本及右截断规则，物理 LF 解析。
`auto_tokenizer_equivalence.rows_compared=5000`、`all_rows_passed=true`：
全部 RAID 行的身份、完整及截断 token-ID SHA256，以及所有保存元数据均相等。
两个 `.auto.tokens.jsonl` / `.rust.tokens.jsonl` 的物理 SHA256 也相同：
`3295f4eb017b3cda1ea4d820da36f105d7c16b46d6a0c380c0872ba0b2cfa94d`。
这是 RAID 自己的新逐行证据，**不是**把第 12 节 P3 的 20,000 行验证复用作 RAID 验证；
5,000 条条件观察亦不是 5,000 个独立来源。

每个条件中人类/AI 各 500 行。以下 `>512` 为完整 token 数大于窗口，`=512`
只表示达到窗口而未损失 token；两项不能用 `scored_tokens=511` 来推断。
定位 `by_condition_and_label[condition][label]` 的 `over_512_count`、
`exactly_512_count` 及 `retained_scored_position_fraction_position_weighted`。

| 条件 | human >512 / =512 | AI >512 / =512 | human 潜在位置加权保留比例 | AI 潜在位置加权保留比例 |
| --- | --- | --- | ---: | ---: |
| clean | 168 / 1 | 0 / 10 | 0.805237685617218 | 1 |
| sentence_merge | 168 / 1 | 0 / 0 | 0.805237685617218 | 1 |
| noise | 168 / 1 | 26 / 0 | 0.805237685617218 | 0.9852368686489776 |
| synonym | 168 / 1 | 0 / 10 | 0.805237685617218 | 1 |
| instruct_paraphrase | 168 / 1 | 5 / 1 | 0.805237685617218 | 0.9997562189560076 |

对完整 token 数 n，完整潜在预测位置为 `max(n-1,0)`，阅读窗口内潜在位置为
`max(min(n,512)-1,0)`；上表为先各自求和再相除，按预测位置数加权。
逐行比例分布另存 `retained_scored_position_fraction_per_row`，不是同一口径：
例如人类逐行比例均值为 `0.9034208997585619`。少于两个 token 的逐行比例未定义。
这些是潜在视野，不是模型实际判断/弃权覆盖；`shared_word_guard_pass_count`
仅说明 ASCII 英文词门槛（各条件 human=500、AI=499），不能替代模型数值有效性判断。

描述性领域分层在 `by_domain`：人类超过窗口的 news=72/250、reviews=96/250，
五条件完全相同；不是五次独立发现。人类完整 token 最大 2,030；AI 的
clean/merge/noise/synonym/Qwen 最大值分别为 512/507/626/512/529。
RAID 因而存在不对称的前缀视野，以及 noise/Qwen 后新增的机器输入截断；不能称两类
都按完整文档接受了模型评分。此观察不识别任何检测效果的成因，不修改队列、阈值或
token cap，也不改变质量受限攻击的主张边界；heuristic 没有 GPT2 阅读窗口。

## Primary background references

`references/background-liang-detectgpt/manifest.json` (SHA256
`0be0ebe0d739561ca0e6f4b4d6b7347961f1aba8174f97b9c6967e75dadaf052`)
binds the final published Liang et al. (2023) PMC HTML, separately versioned
arXiv author PDF, and official Mitchell et al. (2023) PMLR HTML/PDF. Its download
log retains publisher access failures and distinguishes final publication from
author manuscripts. Reading notes give source sections and interpretation
boundaries; citations.bib records verified authors/venue/DOI or PMLR identifiers.
These supply literature context, not project measurements or achieved replication.
No external paper performance figures are imported into our result tables.
