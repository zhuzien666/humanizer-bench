# Data profile: <DataFrame>

**Shape:** 144 rows × 7 cols

## Columns

| Column | Type | n | missing | summary |
|---|---|---|---|---|
| `task` | categorical | 144 | 0 | 4 levels: cars_full60(36), cars_legacy30(36), cars_qm_full60(36), venus_full60(36); min_group_n=36 |
| `detector` | categorical | 144 | 0 | 4 levels: desklib(36), fast(36), hc3(36), radar(36); min_group_n=36 |
| `condition` | categorical | 144 | 0 | 3 levels: clean(48), instruct_paraphrase_v2b(48), sentence_merge(48); min_group_n=48 |
| `working_point` | categorical | 144 | 0 | 3 levels: cal_fpr05(48), cal_fpr_strict(48), default_0.5(48); min_group_n=48 |
| `fpr` | continuous | 144 | 0 | mean=0.0611, sd=0.0667, range=[0, 0.3], skew=1.31 (highly skewed); outliers=3 (IQR) |
| `recall` | continuous | 144 | 0 | mean=0.73, sd=0.332, range=[0, 1], skew=-1.03 (highly skewed) |
| `auroc` | continuous | 144 | 0 | mean=0.944, sd=0.0819, range=[0.647, 1], skew=-2.26 (highly skewed); outliers=12 (IQR) |

## Group structure
- Grouped by: `detector`, `condition`
- Number of groups: 12
- Group size: min=12, median=12, max=12

## Correlations (Pearson, sorted by |r|)
- `recall` ↔ `auroc` : r = 0.450 (moderate)
- `fpr` ↔ `recall` : r = 0.330 (moderate)
- `fpr` ↔ `auroc` : r = -0.312 (moderate)

## Chart suggestions (preliminary)
- 分类 vs 连续，样本量充足 → 箱线图 / 小提琴图，或带误差棒的柱状图（误差棒说明 SD/SEM/CI）
- ≥3 个连续变量 → 相关性热力图（['fpr', 'recall', 'auroc']）或 pairplot 散点矩阵
- 分类维度组合数 = 144（task, detector, condition, working_point 全交叉），**一张图塞不下**——建议按某一维拆成多面板，或选择子集。
- fpr 高度偏态（skew=1.31）→ 考虑对数变换或小提琴图代替均值柱图
- recall 高度偏态（skew=-1.03）→ 考虑对数变换或小提琴图代替均值柱图
- auroc 高度偏态（skew=-2.26）→ 考虑对数变换或小提琴图代替均值柱图

> 这是基于数据形态的**初步建议**。最终图型选择必须结合**论证目标**（你想说什么）—— 详见 `references/chart_selection.md`。