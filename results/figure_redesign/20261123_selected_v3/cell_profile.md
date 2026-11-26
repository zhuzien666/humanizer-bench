# Data profile: <DataFrame>

**Shape:** 72 rows × 5 cols

## Columns

| Column | Type | n | missing | summary |
|---|---|---|---|---|
| `task` | categorical | 72 | 0 | 2 levels: asap2:23349(36), asap2:IN3_exploring_venus(36); min_group_n=36 |
| `detector` | categorical | 72 | 0 | 4 levels: desklib(18), fast(18), hc3(18), radar(18); min_group_n=18 |
| `generator` | categorical | 72 | 0 | 3 levels: gemma(24), mistral(24), qwen(24); min_group_n=24 |
| `condition` | categorical | 72 | 0 | 3 levels: clean(24), instruct_paraphrase_v2b(24), sentence_merge(24); min_group_n=24 |
| `recall_change` | continuous | 72 | 0 | mean=0.0162, sd=0.0536, range=[-0.0167, 0.283], skew=3.91 (highly skewed); outliers=14 (IQR) |

## Group structure
- Grouped by: `generator`
- Number of groups: 3
- Group size: min=24, median=24, max=24

## Chart suggestions (preliminary)
- 分类 vs 连续，样本量充足 → 箱线图 / 小提琴图，或带误差棒的柱状图（误差棒说明 SD/SEM/CI）
- 分类维度组合数 = 72（task, detector, generator, condition 全交叉），**一张图塞不下**——建议按某一维拆成多面板，或选择子集。
- recall_change 高度偏态（skew=3.91）→ 考虑对数变换或小提琴图代替均值柱图

> 这是基于数据形态的**初步建议**。最终图型选择必须结合**论证目标**（你想说什么）—— 详见 `references/chart_selection.md`。

Rows are condition summaries, not resampling units. Every cell uses 60 AI essays. No cell-level bootstrap is used.
