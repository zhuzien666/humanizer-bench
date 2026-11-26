# Data profile: <DataFrame>

**Shape:** 240 rows × 11 cols

## Columns

| Column | Type | n | missing | summary |
|---|---|---|---|---|
| `generator` | categorical | 240 | 0 | 2 levels: mistral(120), qwen(120); min_group_n=120 |
| `detector` | categorical | 240 | 0 | 2 levels: fast_detect_gpt_fulltext_charmean(120), hc3_roberta_fulltext_charmean(120); min_group_n=120 |
| `attack` | categorical | 240 | 0 | 2 levels: instruct_paraphrase(120), sentence_merge(120); min_group_n=120 |
| `category` | categorical | 240 | 0 | 3 levels: substantive_edit(192), format_only(40), unchanged(8); min_group_n=8 |
| `clean_score` | continuous | 240 | 0 | mean=0.673, sd=0.351, range=[0.00183, 0.999], skew=-0.57 (moderately skewed); -> log axis |
| `rewrite_score` | continuous | 240 | 0 | mean=0.562, sd=0.341, range=[0.00056, 0.999], skew=-0.19 (approximately symmetric); -> log axis |
| `delta_score` | continuous | 240 | 0 | mean=-0.111, sd=0.217, range=[-0.881, 0.926], skew=-0.31 (approximately symmetric); outliers=19 (IQR) |
| `token_dissimilarity` | continuous | 240 | 0 | mean=0.082, sd=0.106, range=[0, 0.465], skew=1.75 (highly skewed); outliers=46 (IQR) |
| `word_count_ratio` | continuous | 240 | 0 | mean=0.99, sd=0.028, range=[0.839, 1.01], skew=-3.86 (highly skewed); outliers=64 (IQR) |
| `exact_unchanged` | boolean | 240 | 0 | 2 levels: False(232), True(8); min_group_n=8 |
| `format_only` | boolean | 240 | 0 | 2 levels: False(200), True(40); min_group_n=40 |

## Group structure
- Grouped by: `detector`, `generator`, `category`
- Number of groups: 8
- Group size: min=4, median=30, max=56
- **WARN**: at least one group has n<10 — use box/violin + stripplot rather than mean-only bar chart.

## Correlations (Pearson, sorted by |r|)
- `clean_score` ↔ `rewrite_score` : r = 0.803 (very strong)
- `token_dissimilarity` ↔ `word_count_ratio` : r = -0.666 (strong)
- `clean_score` ↔ `delta_score` : r = -0.354 (moderate)
- `rewrite_score` ↔ `delta_score` : r = 0.273 (weak)
- `rewrite_score` ↔ `word_count_ratio` : r = -0.090 (negligible)
- `clean_score` ↔ `token_dissimilarity` : r = 0.064 (negligible)
- `delta_score` ↔ `word_count_ratio` : r = -0.060 (negligible)
- `clean_score` ↔ `word_count_ratio` : r = -0.050 (negligible)
- `delta_score` ↔ `token_dissimilarity` : r = -0.048 (negligible)
- `rewrite_score` ↔ `token_dissimilarity` : r = 0.035 (negligible)

## Warnings
- 列 'category' 至少有一个类别 n<10 — 小样本必须展示原始数据点，不要只画均值柱状图。
- 列 'exact_unchanged' 至少有一个类别 n<10 — 小样本必须展示原始数据点，不要只画均值柱状图。

## Chart suggestions (preliminary)
- 分类 vs 连续，小样本（每组 n<10）→ **箱线图/小提琴图 + stripplot 叠加原始点**；**避免**只画均值柱状图，会掩盖分布。
- ≥3 个连续变量 → 相关性热力图（['clean_score', 'rewrite_score', 'delta_score', 'token_dissimilarity', 'word_count_ratio']）或 pairplot 散点矩阵
- 分类维度组合数 = 96（generator, detector, attack, category, exact_unchanged, format_only 全交叉），**一张图塞不下**——建议按某一维拆成多面板，或选择子集。
- clean_score 跨数个量级（0.00183 ~ 0.999）→ 用对数 y 轴
- rewrite_score 跨数个量级（0.00056 ~ 0.999）→ 用对数 y 轴
- token_dissimilarity 高度偏态（skew=1.75）→ 考虑对数变换或小提琴图代替均值柱图
- word_count_ratio 高度偏态（skew=-3.86）→ 考虑对数变换或小提琴图代替均值柱图

> 这是基于数据形态的**初步建议**。最终图型选择必须结合**论证目标**（你想说什么）—— 详见 `references/chart_selection.md`。