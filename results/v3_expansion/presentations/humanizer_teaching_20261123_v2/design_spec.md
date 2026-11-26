<!-- ppt-master-schema: design-spec/v1 -->
# humanizer-bench 零基础教学 - Design Spec

## I. Project Information

| Item | Value |
| --- | --- |
| Project Name | humanizer_teaching_20261123_v2 |
| Canvas Format | PPT 16:9, 1280 × 720 |
| Page Count | 40 |
| Primary Language | zh-CN |
| Target Audience | 无AI、统计与编程基础的学生 |
| Communication Intent | 由背景与具体作文判定出发，依次建立概念、问题、软件架构、实验设计和结果解释，最后串联结论与启发 |
| Desired Audience Outcome | 能区分Generator/Rewriter/Detector、正确理解指标与60真人阈值、说明1200实例结构并识别研究结论边界 |
| Core Message / Ask / Action | 评估AI文本检测须联读Threshold、错误代价、比较条件、改写质量和证据链，不能只看Accuracy或单项Recall |
| Delivery Context | 75–90分钟课堂主讲 |
| Artifact Afterlife | 可编辑PPTX与逐页讲者备注，支持课后阅读和追溯数据来源 |
| Reading Mode | presentation |
| Content Strategy | balanced default；沿用已确认40页内容顺序及最新四项修订 |
| Design Style | 一篇作文的证据旅程；free_design |
| AI Image Acquisition Path | not applicable；两张本地论文原图按 user / Existing 副本复用 |
| Generation Mode | continuous |
| Spec Refinement | disabled |
| Speaker Notes | enabled — 用户确认可编辑PPTX和讲者备注 |
| Custom Animations | enabled — 用户明确要求第4页时间轴动画，并委托后续制作；局部揭示用于讲解 |
| Narration Audio | disabled — workflow default，未请求配音 |
| Created Date | 2026-11-24 |

## II. Canvas Specification

| Property | Value |
| --- | --- |
| Format | PPT 16:9 |
| Dimensions | 1280 × 720 |
| viewBox | `0 0 1280 720` |
| Margins | 56 px |
| Content Area | x56–1224, y48–654；底部来源与页码独立 |

## III. Visual Theme

### Theme Style

- **Mode**: custom
- **Mode References**: instructional, narrative
- **Mode Behavior**: 一页解决一个前置问题，具体例子先于规则；以作文判定中的新疑问衔接章节，结果页先读数再解释条件，结尾回收全课问题。
- **Visual style**: custom
- **Visual Style References**: editorial, swiss-minimal
- **Visual Style Behavior**: 浅纸色页面，深色大标题和分栏细线建立层级，图示占主要阅读面积；正交流程、同基线数据和少量大数字交替，章首以大色域重置注意力，正文留出充分呼吸空间。
- **Theme**: 作文→证据链的主线；细线在架构、冻结、结果综合页承载连续关系，结果页让数据成为主视觉。
- **Tone**: 平实、耐心、准确；先讲直觉，再给术语与边界。

### Color Scheme

| Role | HEX | Purpose |
| --- | --- | --- |
| Background | #F7F5EF | 暖白主体 |
| Secondary background | #FFFFFF | 对比平面 |
| Primary | #17324D | 标题与主要数据 |
| Accent | #087F8C | 路径与基线/主效果 |
| Secondary accent | #C65D32 | 风险与改写比较 |
| Body text | #1E293B | 正文 |
| Secondary text | #526475 | 次要说明 |
| Divider | #D7DFE3 | 分隔 |
| Surface | #EAF0F0 | 中性分组面 |
| Grid | #E3E8E8 | 图表网格 |
| Positive | #28775B | 有利变化 |
| Warning | #A66317 | 需要注意 |
| Negative | #B3483D | 误报与不利变化 |

## IV. Typography System

### Font Plan

| Role | Character (Reference) | Primary | English if non-English | Fallback tail |
| --- | --- | --- | --- | --- |
| Title | 中性无衬线、粗体层级 | Microsoft YaHei | Arial | PingFang SC，预览别名 |
| Body | 易读无衬线 | Microsoft YaHei | Arial | PingFang SC，预览别名 |

- **Title stack**: Microsoft YaHei, Arial
- **Body stack**: Microsoft YaHei, Arial
- **Delivery target**: Windows Microsoft PowerPoint；字体不嵌入；macOS预览使用同类CJK别名，不改变导出字体。

### Font Size Hierarchy

| Role | Size |
| --- | --- |
| body | 26 |
| title | 42 |
| subtitle | 32 |
| lead | 30 |
| annotation | 20 |
| footnote | 16 |
| display | 76 |
| data | 44 |
| label | 24 |

## V. Layout Principles

### Deck-wide Direction

- **Hierarchy direction**: 先主张，再视觉证据，最后限定与来源。
- **Composition tendency**: 一页一个教学问题；流程让关系可见，数字用共同尺度，避免信息表格替代讲解。
- **Cross-page continuity**: 贯穿A001；同族比较保持顺序，结果页转入综合时回用输入—评分—门槛—决策主线。
- **Spacing posture**: 概念与章首开放，比较与标定页适度密集，细节在备注。
- **Spacing anchors**: page margin=56, block gap=28, column gutter=36, corner radius=8, body leading=40

## VI. Icon Usage Specification

- **Primary bundled library**: none

| Icon Path | Suitable Scenarios |
| --- | --- |

## VII. Visualization Reference List

| Page | Family | Template | Usage |
| --- | --- | --- | --- |
| P08 | table | comparison_matrix | Confusion Matrix交叉真值与决策 |
| P11 | table | metric_table | 同一排序下的三个Threshold |
| P22 | table | record_table | 生成器家族与选择理由 |
| P23 | table | record_table | 检测器路线与边界 |
| P26 | table | record_table | 三个工作点的定义与经验FPR |
| P27 | table | metric_table | 真实最高顺序统计量 |
| P31 | chart | column_chart | HC3跨题真人误报 |
| P32 | table | metric_table | 两题FPR和v2b Recall联合阅读 |
| P33 | chart | grouped_bar_chart | Cars四检测器三条件检出数 |
| P34 | chart | grouped_bar_chart | HC3分生成器clean/v2b检出数 |
| P35 | table | comparison_matrix | 前后配对决策转移计数 |
| P37 | chart | stacked_bar_chart | 20例保义等级构成 |

## VIII. Image Resource List

| Filename | Dimensions | Ratio | Purpose | Type | Image pattern | Crop Policy | Acquire Via | Status | Reference | text_policy | page_role |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| paper_figure_A2.png | 2100×915 | 2.295082 | P20 对照首块与全文的实际Recall/FPR | Research figure | 左侧完整证据图，右侧中文解读，底部说明事后选择范围 | no-crop | user | Existing | 最新整合稿Figure A2原图副本；Cars/Mistral，RADAR-v2b最大差异为事后从72条件选出，非典型收益 | | local |
| paper_figure_4.png | 2100×795 | 2.641509 | P38 联读两题三条件AUROC与门槛错误 | Research figure | 宽图完整显示于主证据区，右侧给读图规则，底部保留可编辑真实误报计数 | no-crop | user | Existing | 最新整合稿Figure 4原图副本；纵轴0.5起，各条件区间完整，不能以边际区间重叠代替配对检验 | | local |

两张图均逐字节复制，未裁切、重画或覆盖科研成图。其余课堂图保留中文、可编辑的简化表达。论文Figure 3的Default/Strict与课堂FPR05表各自保留，不能混换工作点。

## IX. Content Outline

### Part 1: 背景与动机

#### Slide 01 - 一篇作文，怎样被判成 AI？

- **Audience move**: 不懂技术也能追问一次AI指控需要什么证据
- **Relationships**: 作文判定、误报代价和研究问题形成link
- **Title**: 一篇作文，怎样被判成 AI？
- **Core message**: 误报真人与漏检AI是共同风险
- **Content**: 误报真人与漏检AI是共同风险；使用冻结数值和20例回填评分，不把来源过程未核实的评分称为独立验证的人审。
- **Cover impact**: binding hook：一篇作文，怎样被判成AI？；Reference：作文判定路径连接两种错误代价。

#### Slide 02 - 同一声“像 AI”，可能造成两种错误

- **Audience move**: 从好坏判断转到两种错误
- **Relationships**: 真人被指控与AI被放过形成contrast
- **Title**: 同一声“像 AI”，可能造成两种错误
- **Core message**: 教师视角怕漏检，学生视角怕误报
- **Content**: 教师视角怕漏检，学生视角怕误报；Detector提供分数，不证明作者身份。

#### Slide 03 - Accuracy 很高，就够了吗？

- **Audience move**: 知道总分掩盖错误分布
- **Relationships**: Accuracy与FPR、Recall、Abstention形成contrast
- **Title**: Accuracy 很高，就够了吗？
- **Core message**: 同一个总分可能掩盖不同的错误
- **Content**: 同一个总分可能掩盖不同的错误；需要检查阈值、分母与不能判断的情况。

#### Slide 04 - 研究思路，是被问题一步步推深的

- **Audience move**: 把方法改进理解为对误区的回应
- **Relationships**: 漂亮总分→控制混杂→核对判定→验证改写→跨题与人工审计形成order
- **Title**: 研究思路，是被问题一步步推深的
- **Core message**: 教学重构而非真实时间顺序
- **Content**: 保留五阶段无日期时间轴；最后阶段为回填评分与原文核对，并说明评分流程本身也需审计，非已验证的人审研究。
- **Motion suggestion**: 沿研究思路按问题出现的顺序揭示五个阶段，不标真实时间。

### Part 2: 必备概念

#### Slide 05 - LLM 怎样写出下一段？

- **Audience move**: 知道Token和概率式逐步生成
- **Relationships**: 题目与材料→Token序列→逐步续写形成order
- **Title**: LLM 怎样写出下一段？
- **Core message**: LLM即Large Language Model
- **Content**: LLM即Large Language Model；Token是模型处理的片段，不等于word；本项目固定题目与材料，记录采样设置。

#### Slide 06 - 三个角色，做的是三件事

- **Audience move**: 能区分生成、改写与检测
- **Relationships**: Generator→Rewriter→Detector形成order
- **Title**: 三个角色，做的是三件事
- **Core message**: Generator从题目材料写作文
- **Content**: Generator从题目材料写作文；Rewriter改已有AI文本；Detector输出machine-oriented Score；真人作文不参与改写。

#### Slide 07 - 分数不是判决，还要一条 Threshold

- **Audience move**: 把Score、Threshold、Decision分开
- **Relationships**: Score与Threshold共同决定Decision形成link
- **Title**: 分数不是判决，还要一条 Threshold
- **Core message**: Score高代表更偏AI
- **Content**: Score不等于校准概率。规则score!=0.5且score>τ属于本研究companion分析；core默认仅严格score>threshold，不能假定自定义低阈值会自动排除0.5。

#### Slide 08 - 四格表，装下全部判对与判错

- **Audience move**: 能从真值和指控定位四种结果
- **Relationships**: 真实标签与检测决策交叉形成membership
- **Title**: 四格表，装下全部判对与判错
- **Core message**: Confusion Matrix：TP=AI被检出，FN=AI漏检，FP=真人误报，TN=真人未被指控。
- **Content**: Confusion Matrix：TP=AI被检出，FN=AI漏检，FP=真人误报，TN=真人未被指控。
- **Visualization**: confusion-grid — Confusion Matrix交叉真值与决策；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: confusion-grid=yes

#### Slide 09 - FPR 与 Recall，问的是两群人

- **Audience move**: 能正确找分母
- **Relationships**: 真人群体与AI群体形成contrast
- **Title**: FPR 与 Recall，问的是两群人
- **Core message**: FPR=FP/真人总数
- **Content**: FPR=FP/真人总数；Recall=TP/AI总数；拒绝把二者当作同一个准确率。

#### Slide 10 - 把所有作文都判成 AI，会怎样？

- **Audience move**: 识别类别比例造成的高Accuracy
- **Relationships**: 全判AI策略与60真人180AI场景形成link
- **Title**: 把所有作文都判成 AI，会怎样？
- **Core message**: 情景数据：60真人+180AI，全判AI时Accuracy=180/240=75%，Recall=100%，FPR=100%
- **Content**: 情景数据：60真人+180AI，全判AI时Accuracy=180/240=75%，Recall=100%，FPR=100%；互动先预测再揭示。
- **Motion suggestion**: 先展示预测问题，再揭示全判AI的三个指标。
- **Data class**: scenario

#### Slide 11 - AUROC 看排序，不看某一条线

- **Audience move**: 理解排序能力和工作点不同
- **Relationships**: 相同分数排序与不同Threshold形成contrast
- **Title**: AUROC 看排序，不看某一条线
- **Core message**: 情景数据：真人0.1/0.2/0.3/0.4，AI0.6/0.7/0.8/0.9。τ=.3时FPR25%/Recall100%
- **Content**: 情景数据：真人0.1/0.2/0.3/0.4，AI0.6/0.7/0.8/0.9。τ=.3时FPR25%/Recall100%；τ=.5时0%/100%；τ=.8时0%/25%；三者AUROC均为1，16/16排序对胜出。
- **Data class**: scenario
- **Visualization**: toy-operating-points — 同一排序下的三个Threshold；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: toy-operating-points=yes

#### Slide 12 - 0.5 是本项目的 Abstention

- **Audience move**: 知道中立不等于50%概率
- **Relationships**: neutral状态与非AI指控形成contrast
- **Title**: 0.5 是本项目的 Abstention
- **Core message**: 精确score=.5表示no evidence，任何阈值都不指控
- **Content**: 0.5是适配器的操作性no-evidence sentinel，非校准概率或已验证不确定性估计；本研究分析层无论τ多低都排除0.5；core默认严格比较与低阈值分析层额外guard的范围要分开。

### Part 3: 研究问题

#### Slide 13 - 先排除“题材不同”这种捷径

- **Audience move**: 理解Confounding和控制变量
- **Relationships**: 不同体裁对照与同题对照形成contrast
- **Title**: 先排除“题材不同”这种捷径
- **Core message**: 新闻真人vs指令AI会混入体裁和长度
- **Content**: 新闻真人vs指令AI会混入体裁和长度；同题阅读材料写作使条件更可比，但不能消除所有文风或训练分布差异。

#### Slide 14 - 核心问题，逐渐收束为三个

- **Audience move**: 把全课研究问题组织清楚
- **Relationships**: 阈值迁移、改写稳健性与质量证据形成membership
- **Title**: 核心问题，逐渐收束为三个
- **Core message**: RQ1 开发集阈值能否跨题迁移？RQ2 改写效果是否依赖Detector与Generator？RQ3 自动质量指标是否足以支持Fidelity？
- **Content**: RQ1 开发集阈值能否跨题迁移？RQ2 改写效果是否依赖Detector与Generator？RQ3 自动质量指标是否足以支持Fidelity？

#### Slide 15 - 我们做的是评估系统，不是新 Detector

- **Audience move**: 区分软件贡献与实证发现
- **Relationships**: 可复现实验基础与有边界的观察形成link
- **Title**: 我们做的是评估系统，不是新 Detector
- **Core message**: 软件组织同一输入、可重放评分与配对分析
- **Content**: 区分standard-library core和companion的冻结/审计/回填/离线分析；不声称首次模块化或优于现有benchmark平台，也不把分数变化解释成已识别机制。

### Part 4: 软件架构

#### Slide 16 - 四个接口，让一次比较可替换

- **Audience move**: 理解架构职责边界
- **Relationships**: Dataset→Attack→Detector→Metrics形成order
- **Title**: 四个接口，让一次比较可替换
- **Core message**: Dataset产出Example(text,label,source)，Attack.transform只改AI，Detector.score返回有界分数，Metrics汇总指标
- **Content**: Dataset产出Example(text,label,source)，Attack.transform只改AI，Detector.score返回有界分数，Metrics汇总指标；研究脚本扩展冻结与审计。

#### Slide 17 - 跟着 A001，走完一次实验

- **Audience move**: 从抽象模块理解文本流转
- **Relationships**: 同一AI原文→共享三条件→4Detector→离线多阈值形成order
- **Title**: 跟着 A001，走完一次实验
- **Core message**: A001为教学标识：生成后冻结SHA-256
- **Content**: A001为教学标识：生成后冻结SHA-256；clean/merge/v2b共享给所有Detector；分数只算一次，阈值分析离线复用。

#### Slide 18 - 可复现，先把“到底跑了什么”锁住

- **Audience move**: 认识配置与内容证据
- **Relationships**: source_id、revision、seed、SHA-256与checkpoint形成link
- **Title**: 可复现，先把“到底跑了什么”锁住
- **Core message**: 记录题目、输入输出哈希、模型revision、参数、随机种子、版本、UTC、逐条检查点
- **Content**: 记录题目、输入输出哈希、模型revision、参数、随机种子、版本、UTC、逐条检查点；失败也留存；Seed本身不等于跨环境逐字确定性。

#### Slide 19 - 全文分块，是覆盖全文而非读懂全局

- **Audience move**: 理解Full-text契约和局限
- **Relationships**: 字符覆盖、chunk得分与加权平均形成order
- **Title**: 全文分块，是覆盖全文而非读懂全局
- **Core message**: 每个Detector按自身Tokenizer切分，覆盖全部字符不重叠，按字符数加权且保留neutral chunks
- **Content**: 各Detector按原生Tokenizer覆盖全部非重叠字符，512-token预算含特殊Token；中立块也加权。Scenario 200/.2、500/.8、300/.5得.59。相反证据若恰抵消为.5，保留rawmean，将decision score向零移动一个浮点步，区别于全中立文档；没有跨块上下文。

#### Slide 20 - 只看开头与覆盖全文，结论会一样吗？

- **Audience move**: 区分工程一致性与科学有效性
- **Relationships**: 同一组扩充文本在first-chunk与full-text策略下形成contrast；Recall与FPR需共同阅读。
- **Title**: 只看开头与覆盖全文，结论会一样吗？
- **Core message**: 相同冻结Chunk证据能暴露首块与全文策略的条件性差异；事后最大值不代表典型收益。
- **Content**: 复用整合稿Figure A2。Cars/Mistral/RADAR/v2b/default_0.5：first Recall32/60，full49/60，差+28.3pp，配对CI[16.7,40.0]pp，FPR6/60→10/60，弃权各0/120。这是72条件中的事后最大差异，非平均效果，区间未校正选择。历史复算门禁移入备注保留。

- **Images**: paper_figure_A2.png，完整保留论文两面板，中文解读置于图外，不覆盖证据。

### Part 5: 实验设计

#### Slide 21 - 三道题，各有不同职责

- **Audience move**: 能说明开发集与测试集为何隔离
- **Relationships**: 开发题冻结阈值后迁移到两测试题形成order
- **Title**: 三道题，各有不同职责
- **Core message**: Dev Electoral College/task23337仅60真人
- **Content**: 保留Dev60Human与两题各60Human+180AI；Dev/Test是研究任务划分，均来自发行方train release。Held-out仅指未参与当前阈值拟合，不意味着此前未见任何研究结果。旧Cars30探索历史保留。

#### Slide 22 - 为什么选 Qwen、Mistral、Gemma？

- **Audience move**: 理解跨家族与资源约束的取舍
- **Relationships**: 三生成器家族形成membership
- **Title**: 为什么选 Qwen、Mistral、Gemma？
- **Core message**: Qwen3-8B、Mistral-7B-Instruct-v0.3、Gemma-2-9B-it，均4-bit MLX
- **Content**: Qwen3-8B、Mistral-7B-Instruct-v0.3、Gemma-2-9B-it，均4-bit MLX；异构家族+本地16GiB可运行；固定题材避免genre confound，但不代表所有LLM。
- **Visualization**: generator-roster — 生成器家族与选择理由；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: generator-roster=yes

#### Slide 23 - 四个 Detector，覆盖哪些路线？

- **Audience move**: 理解方法差异与覆盖边界
- **Relationships**: 统计代理与监督分类器形成contrast
- **Title**: 四个 Detector，覆盖哪些路线？
- **Core message**: Fast为distilgpt2单模型Fast-DetectGPT风格代理，不是原论文配置
- **Content**: Fast为distilgpt2单模型Fast-DetectGPT风格代理，不是原论文配置；HC3/RADAR是RoBERTa体系，RADAR有抗改写训练；Desklib为DeBERTa-v3-large；不是四套完全独立理论。
- **Visualization**: detector-roster — 检测器路线与边界；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: detector-roster=yes

#### Slide 24 - 一篇 AI 原文，分成三个条件

- **Audience move**: 知道弱扰动和强改写的控制作用
- **Relationships**: clean原文与其merge/v2b形成parent
- **Title**: 一篇 AI 原文，分成三个条件
- **Core message**: clean基线
- **Content**: clean为基线；merge是可能损伤语法的结构敏感性对照，不是保义认证；v2b为跨家族逐段强改写，全部360篇原样保留，门禁不用于筛选。

#### Slide 25 - 1,200 个实例，不是1,200篇独立作文

- **Audience move**: 正确数出样本和重复测量
- **Relationships**: 120真人、360AI原文与720派生版本形成parent
- **Title**: 1,200 个实例，不是1,200篇独立作文
- **Core message**: 每题60+180+180+180=600
- **Content**: 每题60+180+180+180=600；两题1200实例×4=4800评分；真人三条件共享；300新AI+60复用；真正测试原始文本120真人+360AI。

#### Slide 26 - 只用真人，怎样标定 Threshold？

- **Audience move**: 知道human-only能标定FPR不能定Recall
- **Relationships**: 60真人排序与3工作点形成order
- **Title**: 只用真人，怎样标定 Threshold？
- **Core message**: 将60分数升序s(1)…s(60)
- **Content**: 将60分数升序s(1)…s(60)；default=.5是惯例非拟合；strict=s(60)故0/60；fpr05=s(57)故至多3/60，遇ties或neutral可更少。
- **Visualization**: calibration-rules — 三个工作点的定义与经验FPR；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: calibration-rules=yes

#### Slide 27 - 用 HC3 的真实60分数算一次

- **Audience move**: 能从顺序统计量落实阈值与边界
- **Relationships**: 最高5分与strict/fpr05形成link
- **Title**: 用 HC3 的真实60分数算一次
- **Core message**: s56=.00896637、s57=.026041447、s58=.04612703、s59=.04950591、s60=.083444784
- **Content**: s56=.00896637、s57=.026041447、s58=.04612703、s59=.04950591、s60=.083444784；strict取s60，fpr05取s57。等于τ不会被指控；默认.5反而高于两个标定阈值。
- **Motion suggestion**: 先展示等于Threshold的疑问，再给出严格大于规则的答案。
- **Visualization**: hc3-order-stats — 真实最高顺序统计量；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: hc3-order-stats=yes

#### Slide 28 - 先冻结，再看 Test Set

- **Audience move**: 理解为什么禁止测试反馈
- **Relationships**: Dev标定→注册冻结→Test迁移→离线分析形成order
- **Title**: 先冻结，再看 Test Set
- **Core message**: 模型revision、输入哈希、阈值与脚本先锁定
- **Content**: 明确本地prespecified protocol及append-only授权，不暗示在外部公开注册；阈值冻结后测试不可反向调Prompt/阈值/样本，扩充动机来自已有探索必须披露。

#### Slide 29 - 改得多、读得顺，不等于意思没变

- **Audience move**: 理解三个自动轴与人审分工
- **Relationships**: Intensity、Similarity、Fluency和Human Review形成contrast
- **Title**: 改得多、读得顺，不等于意思没变
- **Core message**: 工程门禁：token_dissimilarity≥.15、词数比[.8,1.2]、非格式改写
- **Content**: Edit Intensity、MiniLM Cosine、Pythia全文ΔPPL分别是代理；内容核对关注Facts/Stance/Qualifiers；现有Returned Ratings的评分者身份、数量、独立性、AI辅助及实际遮蔽执行仍未核实。

#### Slide 30 - 为什么一定要 Paired Comparison？

- **Audience move**: 知道前后同一文本需要配对
- **Relationships**: 同一source_id前后决策与Lost/Recovered形成link
- **Title**: 为什么一定要 Paired Comparison？
- **Core message**: 同一AI原文与其改写对齐
- **Content**: 同一AI原文与其改写对齐；Lost=1→0，Recovered=0→1，净变化=(Recovered−Lost)/N；Paired Bootstrap 4000 seed0保持对应，不把派生文本当独立样本。

### Part 6: 结果分析

#### Slide 31 - 开发集5%，迁移后可能变成18.3%

- **Audience move**: 区分拟合FPR和外部测试FPR
- **Relationships**: 相同HC3阈值与三题FPR形成contrast
- **Title**: 开发集5%，迁移后可能变成18.3%
- **Core message**: HC3 cal_fpr05：Dev3/60，Cars2/60[0.9,11.4]%，Venus11/60[10.6,29.9]%
- **Content**: HC3 cal_fpr05：Dev3/60，Cars2/60[0.9,11.4]%，Venus11/60[10.6,29.9]%；Dev拟合值不是未来总体误报保证；测试Abstention均0。
- **Visualization**: fpr-transport — HC3跨题真人误报；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: fpr-transport=yes

#### Slide 32 - Recall 要和 FPR 成对读

- **Audience move**: 能联合比较误报和检出
- **Relationships**: 各Detector在相同Dev目标下的实际测试FPR与v2b Recall形成link
- **Title**: Recall 要和 FPR 成对读
- **Core message**: cal_fpr05：Cars FPR/Recall Fast5/60+165/180,HC3 2/60+153/180,RADAR1/60+45/180,Desklib1/60+180/180
- **Content**: cal_fpr05：Cars FPR/Recall Fast5/60+165/180,HC3 2/60+153/180,RADAR1/60+45/180,Desklib1/60+180/180；Venus分别2/60+175/180,11/60+95/180,10/60+169/180,6/60+180/180。
- **Visualization**: joint-errors — 两题FPR和v2b Recall联合阅读；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: joint-errors=yes

#### Slide 33 - 强改写，并不总让检测变差

- **Audience move**: 从单向规避假设到条件效应
- **Relationships**: Cars各Detector clean/merge/v2b形成contrast
- **Title**: 强改写，并不总让检测变差
- **Core message**: cal_fpr05 Cars Recall：Fast179/128/165，HC3114/123/153，RADAR116/62/45，Desklib180/180/180，分母180
- **Content**: cal_fpr05 Cars Recall：Fast179/128/165，HC3114/123/153，RADAR116/62/45，Desklib180/180/180，分母180；v2b−clean配对CI分别−7.8[−12.2,−3.9]、+21.7[14.4,28.9]、−39.4[−47.2,−31.7]、0[0,0]pp。
- **Visualization**: cars-condition-recall — Cars四检测器三条件检出数；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: cars-condition-recall=yes

#### Slide 34 - 拆开 Generator，才看见平均数里面

- **Audience move**: 理解混合效应与分层
- **Relationships**: HC3 Cars的Qwen/Mistral/Gemma clean→v2b形成contrast
- **Title**: 拆开 Generator，才看见平均数里面
- **Core message**: cal_fpr05：Qwen59→56/60、Mistral53→55/60、Gemma2→42/60
- **Content**: cal_fpr05：Qwen59→56/60、Mistral53→55/60、Gemma2→42/60；合计114→153/180；Gemma clean AUROC=.2636，不能全部归为阈值问题。
- **Visualization**: hc3-generator-recall — HC3分生成器clean/v2b检出数；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: hc3-generator-recall=yes

#### Slide 35 - 净变化很小，也可能大规模翻转

- **Audience move**: 识别抵消和个体不稳定
- **Relationships**: HC3 Venus clean×v2b决策形成membership
- **Title**: 净变化很小，也可能大规模翻转
- **Core message**: cal_fpr05：2×2行为行clean 0/1列v2b 0/1，[[45,35],[40,60]]
- **Content**: cal_fpr05：2×2行为行clean 0/1列v2b 0/1，[[45,35],[40,60]]；100→95/180，Lost40与Recovered35抵消，75/180改变决策；净Recall −2.8pp CI[−12.2,+6.7]。
- **Visualization**: venus-transitions — 前后配对决策转移计数；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: venus-transitions=yes

#### Slide 36 - v2b 确实改了，但没有被“认证保义”

- **Audience move**: 把有效编辑与语义保留分开
- **Relationships**: 284通过与76未过工程门禁形成contrast
- **Title**: v2b 确实改了，但没有被“认证保义”
- **Core message**: 360全部保留，284/360=78.9%有效编辑
- **Content**: 360全部保留，284/360=78.9%有效编辑；76均词数比超1.2；Edit中位.5900，MiniLM cosine中位.9656，Pythia ΔPPL中位+3.7353；这些不是Fidelity证书。

#### Slide 37 - 20 例 Returned Ratings，补充了什么？

- **Audience move**: 理解人审发现及其外推边界
- **Relationships**: preserved7、minor8、major5形成membership
- **Title**: 20 例 Returned Ratings，补充了什么？
- **Core message**: 预先固定20例，preserved7/20，minor_drift8/20，major_drift5/20，Fluency中位4/5
- **Content**: 固定20例回填评分：preserved7、minor8、major5，Reported Fluency中位4/5，17例为4分；20例不等于20名评分者。major组cosine中位.9521的解释以回填标签为条件；不验证标签、不推出统计独立或零相关、不外推360、不删样本。
- **Visualization**: human-fidelity — 20例保义等级构成；源值保持原分子分母，场景数据明确标注。
- **Native-ready**: human-fidelity=yes

#### Slide 38 - Desklib 很强，但不能说“完美可靠”

- **Audience move**: 把样本内强结果与未知风险分开
- **Relationships**: 两题v2b完美排序与非零真人FPR形成contrast
- **Title**: Desklib 很强，但不能说“完美可靠”
- **Core message**: cal_fpr05 v2b两题均180/180检出，AUROC均1
- **Content**: 完整复用整合稿Figure 4，两题/三条件/四Detector AUROC与类分层Bootstrap区间，纵轴从.5起。边际区间重叠不是配对检验。v2b/Desklib/cal_fpr05两题Recall180/180，AUROC1，Cars FP1/60、Venus6/60，Recall Wilson CI[97.9,100]%，弃权各0/240；非总体零风险。

- **Images**: paper_figure_4.png，完整保留AUROC图与图例，各模型和两题均不裁切。

### Part 7: 结论与启发

#### Slide 39 - 把发现连起来：问题从来不只在改写

- **Audience move**: 能把前述发现纳入同一解释框架
- **Relationships**: 可比输入→排序/阈值→条件效应→质量审计形成order
- **Title**: 把发现连起来：问题从来不只在改写
- **Core message**: 同题共享文本使比较可读
- **Content**: 将公平输入、排序/门槛、异构条件效应、质量及评分来源审计连接；回填评分是条件性补充记录，非独立验证的保义证据；不形成通用Detector排行榜。

#### Slide 40 - 最终启发：评估的对象，是整条决策链

- **Audience move**: 将课程知识迁移为评估原则
- **Relationships**: 输入、分数、门槛、决策、后果与证据边界形成order
- **Title**: 最终启发：评估的对象，是整条决策链
- **Core message**: 三条结论：先保证比较公平再比较模型
- **Content**: 比较公平；检出/误报/弃权与迁移；改写质量和检测变化分别证明，自动代理和回填评分来源均需审计。Detector提供复核线索，不单独认证作者身份。
- **Closing impact**: binding takeaway：比较公平、错误成对、质量单证；Reference：把输入—分数—门槛—决策—复核连回开场。

## X. Speaker Notes Requirements

- **Generation**: enabled
- **Filename**: match each SVG filename under `notes/`
- **Content**: 每页中文口语讲解、首次英文术语解释、图示阅读顺序、必要数值推导、过渡与来源。结果引用sources中冻结副本，最新回填评分（评分来源与过程尚未独立核实）优先于旧报告“未提交”的历史状态。教学例子标Scenario。不得宣称1200独立原文、全体v2b严格保义、Fast为原论文配置或测试集用于调参。
- **Total duration**: 75–90分钟
- **Notes style**: patient, conversational, interactive
- **Presentation purpose**: 从零建立概念与实验逻辑，最终能连贯理解本项目的发现及适用边界。
