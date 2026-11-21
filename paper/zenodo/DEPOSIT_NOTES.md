# Zenodo 稿件准备说明

当前是**本地预印本候选稿**，不是已上传、已发表或可以直接自动发布的记录。
用户明确要求作者信息待定。没有代填作者、单位、ORCID、作者贡献、基金或DOI。

## 当前文件

- `manuscript.md`：完整英文软件文章，包含摘要、相关工作、设计、同题示例、
  结果、验证、限制、AI辅助披露、参考文献与证据索引。可继续编辑。
- `humanizer_bench_preprint.pdf`：由上述稿件排版的阅读版；作者信息明确待定。
- `evidence-index.json`、`evidence/`：论文的结果来源映射与选定JSON。
- `humanizer-essay-demo.zip`：现成分数复算示例；包内有独立来源和许可说明。
- `metadata.draft.json`：给维护者填写的元数据草案，不是有效API提交载荷。
- `render_preprint.py`、`figures/`：排版源与原始结果图。

候选归档包是这些文件的本地集合。最终上传哪些文件、采用什么许可及是否拆分论文/
软件/数据记录，由确认后的作者决定；本次没有实际执行上传或预留DOI。

## 发布前人工确认

1. 确定真实作者名单、署名顺序与单位。ORCID如有则填写，不用虚构。
2. 人类作者审阅正文、结果解释、AI辅助范围，并同意承担责任。
3. 确定论文许可；软件MIT、第三方语料许可与论文许可分开，不由现有软件许可推定。
4. 确认材料/数据可公开分发，保留ASAP2出处与原许可边界。候选包保留原始实验
   元数据中的历史路径；如需公开脱敏，应另做明确标识的派生版本，不覆盖原证据。
5. 设定真实发布日期与正式版本；如希望正文含DOI，先由维护者创建草稿并预留，
   再加入真实DOI重排。当前不放虚构的DOI或公共软件发布地址。
6. 外部试用仅记录技术复算和辅助使用范围。此包不含参与者反馈原文、原始回传ZIP、
   对话或个人路径日志。匿名引用许可尚未提供，不以此推断同意公开。

当前摘要/表格数字来自已保存结果；没有为稿件新增实验、调阈值或改样本。
未来向JOSS投稿时再按当时的稿件规范整理短稿，本稿没有宣称已达到期刊投稿条件。

## 已核验的官方说明

2026-11-21查阅：

- [Creators](https://help.zenodo.org/docs/deposit/describe-records/creators/)：作者元数据。
- [Licenses and rights](https://help.zenodo.org/docs/deposit/describe-records/licenses/)：许可与混合许可。
- [Resource types](https://help.zenodo.org/docs/deposit/describe-records/resource-type/)：记录类型及混合资源。
- [Reserve DOI](https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/)：草稿预留与正式DOI。

这些链接是准备依据；没有通过API或浏览器对账户做任何写入。
