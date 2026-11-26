# Data profile: <DataFrame>

**Shape:** 40 rows × 5 cols

## Columns

| Column | Type | n | missing | summary |
|---|---|---|---|---|
| `detector` | categorical | 40 | 0 | 2 levels: hc3(20), radar(20); min_group_n=20 |
| `generator` | categorical | 40 | 0 | 3 levels: mistral(18), gemma(12), qwen(10); min_group_n=10 |
| `token_dissimilarity` | continuous | 40 | 0 | mean=0.598, sd=0.0704, range=[0.49, 0.796], skew=0.90 (moderately skewed); outliers=2 (IQR) |
| `human_fluency` | ordinal | 40 | 0 | 3 levels: 4(34), 3(4), 5(2); min_group_n=2 |
| `absolute_score_change` | continuous | 40 | 0 | mean=0.129, sd=0.228, range=[0.000875, 0.996], skew=2.70 (highly skewed); outliers=3 (IQR); -> log axis |

## Group structure
- Grouped by: `detector`
- Number of groups: 2
- Group size: min=20, median=20, max=20

## Correlations (Pearson, sorted by |r|)
- `token_dissimilarity` ↔ `absolute_score_change` : r = 0.382 (moderate)

## Warnings
- 列 'human_fluency' 至少有一个类别 n<10 — 小样本必须展示原始数据点，不要只画均值柱状图。

## Chart suggestions (preliminary)
- 分类 vs 连续，样本量充足 → 箱线图 / 小提琴图，或带误差棒的柱状图（误差棒说明 SD/SEM/CI）
- 两连续变量 token_dissimilarity vs absolute_score_change → 散点图（含回归拟合 + r 值）
- 分类维度组合数 = 18（detector, generator, human_fluency 全交叉），**一张图塞不下**——建议按某一维拆成多面板，或选择子集。
- absolute_score_change 跨数个量级（0.000875 ~ 0.996）→ 用对数 y 轴

> 这是基于数据形态的**初步建议**。最终图型选择必须结合**论证目标**（你想说什么）—— 详见 `references/chart_selection.md`。

There are 20 rated texts, repeated across two detector views, not 40 independent human ratings. Correlations are descriptive only.
