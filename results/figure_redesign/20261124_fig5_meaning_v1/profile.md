# Data profile: <DataFrame>

**Shape:** 40 rows × 8 cols

## Columns

| Column | Type | n | missing | summary |
|---|---|---|---|---|
| `case_id` | unknown | 40 | 0 |  |
| `detector` | categorical | 40 | 0 | 2 levels: hc3(20), radar(20); min_group_n=20 |
| `meaning` | categorical | 40 | 0 | 3 levels: minor_drift(16), preserved(14), major_drift(10); min_group_n=10 |
| `token_dissimilarity` | continuous | 40 | 0 | mean=0.598, sd=0.0704, range=[0.49, 0.796], skew=0.90 (moderately skewed); outliers=2 (IQR) |
| `semantic_cosine` | continuous | 40 | 0 | mean=0.961, sd=0.0105, range=[0.939, 0.979], skew=-0.42 (approximately symmetric) |
| `human_fluency` | ordinal | 40 | 0 | 3 levels: 4(34), 3(4), 5(2); min_group_n=2 |
| `absolute_score_change` | continuous | 40 | 0 | mean=0.129, sd=0.228, range=[0.000875, 0.996], skew=2.70 (highly skewed); outliers=3 (IQR); -> log axis |
| `signed_score_change` | continuous | 40 | 0 | mean=-0.0857, sd=0.248, range=[-0.996, 0.201], skew=-2.41 (highly skewed); outliers=6 (IQR) |

## Group structure
- Grouped by: `meaning`, `detector`
- Number of groups: 6
- Group size: min=5, median=7, max=8
- **WARN**: at least one group has n<10 — use box/violin + stripplot rather than mean-only bar chart.

## Correlations (Pearson, sorted by |r|)
- `absolute_score_change` ↔ `signed_score_change` : r = -0.926 (very strong)
- `token_dissimilarity` ↔ `semantic_cosine` : r = -0.511 (strong)
- `token_dissimilarity` ↔ `absolute_score_change` : r = 0.382 (moderate)
- `token_dissimilarity` ↔ `signed_score_change` : r = -0.311 (moderate)
- `semantic_cosine` ↔ `absolute_score_change` : r = -0.040 (negligible)
- `semantic_cosine` ↔ `signed_score_change` : r = -0.033 (negligible)

## Warnings
- 列 'human_fluency' 至少有一个类别 n<10 — 小样本必须展示原始数据点，不要只画均值柱状图。

## Chart suggestions (preliminary)
- 分类 vs 连续，小样本（每组 n<10）→ **箱线图/小提琴图 + stripplot 叠加原始点**；**避免**只画均值柱状图，会掩盖分布。
- ≥3 个连续变量 → 相关性热力图（['token_dissimilarity', 'semantic_cosine', 'absolute_score_change', 'signed_score_change']）或 pairplot 散点矩阵
- 分类维度组合数 = 18（detector, meaning, human_fluency 全交叉），**一张图塞不下**——建议按某一维拆成多面板，或选择子集。
- absolute_score_change 跨数个量级（0.000875 ~ 0.996）→ 用对数 y 轴
- signed_score_change 高度偏态（skew=-2.41）→ 考虑对数变换或小提琴图代替均值柱图

> 这是基于数据形态的**初步建议**。最终图型选择必须结合**论证目标**（你想说什么）—— 详见 `references/chart_selection.md`。