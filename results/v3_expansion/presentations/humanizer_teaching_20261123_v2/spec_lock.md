<!-- ppt-master-schema: spec-lock/v1 -->
# Execution Lock

## canvas
- viewBox: 0 0 1280 720
- format: PPT 16:9

## communication
- primary_language: zh-CN
- audience: 无AI、统计与编程基础的学生
- objective: 由背景与概念进入架构和实验，能解释指标、阈值、样本结构与有边界的结论。
- core_message: 联读Threshold、错误代价、比较条件、改写质量与证据链，不能只看单项Accuracy或Recall。
- consumption_mode: presentation

## mode
- mode: custom
- mode_references: instructional, narrative
- mode_behavior: 一页解决一个前置问题，具体例子先于规则，以作文判定中的新疑问衔接章节，结果先读数再解释条件，结尾回收全课问题。

## visual_style
- visual_style: custom
- visual_style_references: editorial, swiss-minimal
- visual_style_behavior: 浅纸色页面，深色大标题和分栏细线建立层级，图示占主要阅读面积；正交流程、同基线数据和少量大数字交替，章首以大色域重置注意力，正文留出充分呼吸空间。

## colors
- background: #F7F5EF
- secondary_bg: #FFFFFF
- primary: #17324D
- accent: #087F8C
- secondary_accent: #C65D32
- body_text: #1E293B
- secondary_text: #526475
- divider: #D7DFE3
- surface: #EAF0F0
- grid: #E3E8E8
- positive: #28775B
- warning: #A66317
- negative: #B3483D

## typography
- font_family: Microsoft YaHei, Arial
- title_family: Microsoft YaHei, Arial
- body_family: Microsoft YaHei, Arial
- body: 26
- title: 42
- subtitle: 32
- lead: 30
- annotation: 20
- footnote: 16
- display: 76
- data: 44
- label: 24

## icons
- library: none
- inventory: none

## page_rhythm
- P01: anchor
- P02: dense
- P03: breathing
- P04: dense
- P05: dense
- P06: dense
- P07: dense
- P08: dense
- P09: dense
- P10: breathing
- P11: dense
- P12: dense
- P13: dense
- P14: anchor
- P15: breathing
- P16: dense
- P17: dense
- P18: dense
- P19: dense
- P20: dense
- P21: dense
- P22: dense
- P23: dense
- P24: dense
- P25: dense
- P26: dense
- P27: dense
- P28: dense
- P29: dense
- P30: dense
- P31: anchor
- P32: dense
- P33: dense
- P34: dense
- P35: dense
- P36: dense
- P37: dense
- P38: dense
- P39: anchor
- P40: anchor

## page_visualizations
- P08: table/comparison_matrix
- P11: table/metric_table
- P22: table/record_table
- P23: table/record_table
- P26: table/record_table
- P27: table/metric_table
- P31: chart/column_chart
- P32: table/metric_table
- P33: chart/grouped_bar_chart
- P34: chart/grouped_bar_chart
- P35: table/comparison_matrix
- P37: chart/stacked_bar_chart

## images
- coverage-reference: images/paper_figure_A2.png | source=user | crop=no-crop
- auroc-reference: images/paper_figure_4.png | source=user | crop=no-crop

## pptx_structure
- mode: flat

## forbidden
- `mask`, `<style>`, `class`, external CSS, `<foreignObject>`, `textPath`, `@font-face`, `<animate*>`, `<set>`, `<script>` / event attributes, `<iframe>`
- HTML named entities in text; write typography as raw Unicode and escape XML reserved characters
- 不需要生成附录了 (user)
