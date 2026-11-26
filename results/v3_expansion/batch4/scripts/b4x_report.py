"""Render the frozen analysis into a stand-alone, reviewable Chinese summary."""
from b4x_common import *
from b4x_analysis import save_text


def rate(value):
    lo, hi = value['wilson95']
    return f"{value['numerator']}/{value['denominator']} = {value['estimate']:.1%} [{lo:.1%}, {hi:.1%}]"


def main():
    verify_authorization()
    data = read_json(AREA / 'batch4_statistics.json')
    registration = read_json(BASE)
    cells = {(r['view'], r['generator'], r['detector'], r['working_point'], r['condition']): r for r in data['cells']}
    effects = {(r['view'], r['generator'], r['detector'], r['working_point'], r['after_condition']): r for r in data['rewrite_effects']}
    lines = ['# Batch 4 全量测试结果', '', '## 完成范围与冻结口径', '',
             '- 1,200 篇冻结文本 × 4 检测器 = 4,800 条全文评分。按单模型顺序运行，逐条不可覆盖检查点。',
             '- 每题 60 真人 + 180 clean + 180 sentence_merge + 180 v2b。全部 360 篇 v2b 原样保留，不按编辑门禁或质量筛选。',
             '- 所有决策为 `score != 0.5 AND score > τ`。中立分数不作指控，仍在所有分母中。完整分块、字符加权与中立比例均已归档。',
             '- 阈值、模型 revision、输入清单与旧注册文件均未修改；授权以追加补充记录引用。未启用远端 CI，未 push。',
             '- FPR、Recall、弃权率报告分子/分母及 Wilson 95% CI。AUROC 报告胜出/同分对数和类分层 bootstrap 95% CI，不能将共享作文的排序对视为独立二项试验。',
             '- 配对 bootstrap 4,000 次、seed=0，按真人/AI 类分层，以同一 source_id 对齐 clean 与改写；净变化均为 after − before。区间为逐项区间，未作多重比较校正。', '',
             '## 历史重合门禁', '']
    gate = read_json(EXEC / 'history_gate_passed.json')
    lines += [f"150 个输入、300 条唯一新评分对应 480 条旧归档视图行全部通过。最大文档分数绝对差 {gate['maximum_absolute_score_difference']:.17g}。容差 rel_tol=abs_tol=1e-12，默认决策/弃权、分块身份和 neutral fraction 完全一致。运行计时元数据不作文本分块身份比较。", '',
              '## 冻结阈值迁移与实际真人 FPR', '', '| 检测器 | 工作点 | τ | 开发集（拟合） | Cars 测试 | Venus 测试 |', '|---|---|---:|---|---|---|']
    for key in KEYS:
        for point in ('default_0.5', 'cal_fpr_strict', 'cal_fpr05'):
            frozen = registration['thresholds'][key][point]
            a, b = [cells[v, 'pooled', key, point, 'clean'] for v in ('cars_full60', 'venus_full60')]
            lines.append(f"| {key} | {point} | {frozen['threshold']:.17g} | {rate(frozen['fpr'])} | {rate(a['human_fpr'])} | {rate(b['human_fpr'])} |")
    lines += ['', '开发集的 0/60 或 3/60 是用于选阈值的经验值，不保证新题目的总体 FPR。完整 FPR 漂移百分点、默认→标定阈值的配对 Recall/FPR 变化与区间见 JSON 的 `threshold_transport` / `threshold_effects`。', '',
              '## 强改写 v2b 的真实鲁棒性', '']
    for view, title in (('cars_full60', 'Cars / task23349'), ('venus_full60', 'Exploring Venus')):
        lines += ['### ' + title, '', '| 检测器 | 工作点 | Clean Recall | Merge Recall | v2b Recall | v2b − clean（百分点，配对95% CI） | AI 翻转 1→0 / 0→1 | 总弃权率（v2b） |', '|---|---|---|---|---|---|---|---|']
        for key in KEYS:
            for point in ('default_0.5', 'cal_fpr_strict', 'cal_fpr05'):
                c, m, v = [cells[view, 'pooled', key, point, x] for x in CONDITIONS]
                e = effects[view, 'pooled', key, point, 'instruct_paraphrase_v2b']
                delta = e['delta_recall']; lo, hi = delta['bootstrap95']
                t = e['ai_transitions']
                lines.append(f"| {key} | {point} | {rate(c['ai_recall'])} | {rate(m['ai_recall'])} | {rate(v['ai_recall'])} | {100*delta['estimate']:+.1f} [{100*lo:+.1f}, {100*hi:+.1f}] | {t['losses_1_to_0']} / {t['recoveries_0_to_1']} | {rate(v['abstention_rate'])} |")
        lines += ['', '| 检测器 | Clean AUROC | Merge AUROC | v2b AUROC |', '|---|---|---|---|']
        for key in KEYS:
            values = []
            for condition in CONDITIONS:
                a = cells[view, 'pooled', key, 'default_0.5', condition]['auroc']
                lo, hi = a['bootstrap95']
                values.append(f"{a['estimate']:.4f} [{lo:.4f}, {hi:.4f}]（{a['wins']}胜/{a['ties']}同分，共{a['denominator']}对）")
            lines.append('| ' + key + ' | ' + ' | '.join(values) + ' |')
    q = data['v2b_quality_context']
    lines += ['', f"v2b 差异度中位数 {q['token_dissimilarity_median']:.4f}，有效编辑 {q['effective_edit_n']}/{q['n_all_retained']}，MiniLM 全文余弦中位数 {q['semantic_cosine_median']:.4f}，Pythia 全文 ΔPPL 中位数 {q['delta_ppl_median']:.4f}。这不是严格保义认证。人工盲审尚未提交，不能把低检出率直接解释为无损规避。", '',
              '## 原 30 篇子集与 60 篇全集', '',
              '`cars_legacy30` 单列原 30 真人及 Qwen/Mistral 各 30 个旧原文对应的三条件。旧样本的 clean/merge 已过历史复算门禁，v2b 是 Batch 3 新改写，不能称为旧版 v2b 复算。', '',
              '`cars_qm_full60` 将同两家生成器各扩到 60，并使用 60 真人，供样本量敏感性描述。`cars_full60` 还包含 Gemma，不把新增家族带来的组成变化归因于样本量。嵌套样本的旧/新差异只作描述，不作独立样本检验。全矩阵包含 pooled 与各生成器分层。', '',
              '## 文件与复核入口', '',
              '- `batch4_full_matrix.csv` 与 `batch4_statistics.json` — 全部工作点、题目/原30/同家族60视图、生成器、条件的分子分母、区间、AUROC 与弃权率。',
              '- `batch4_paired_effects.csv` — clean→merge/v2b 与默认→冻结标定阈值的配对净变化和双向翻转；JSON 另含完整 2×2 转移及各单元比例。',
              '- `execution/test_scores4800.jsonl` — 含逐条分数、完整 `details.chunks` 与中立状态，引用各不可覆盖检查点。',
              '- `figures/b4_fig1_threshold_transport.png` — 跨题真人 FPR 迁移。',
              '- `figures/b4_fig2_v2b_recall_vs_fpr.png` — 强改写 Recall 与真人误报的联读。',
              '- `figures/b4_fig3_auroc_rewrite_robustness.png` — 三条件排序鲁棒性。',
              '- `figures/b4_fig4_legacy30_vs_expanded60.png` — 原30 vs 同家族扩充60。各图另有 PDF。',
              '- 20篇盲审包仍为 `../blind_review20/` 与 `../blind_review20.zip`。尚未填写的表格不会被当作人工结果。', '',
              '人工填写完成后运行下列独立离线入口（输出目录必须是 Batch4 内尚不存在的新目录）', '',
              '```sh', '.venv/bin/python -B results/v3_expansion/batch4/scripts/merge_blind_review.py \\',
              '  --ratings /absolute/path/to/completed/ratings.csv \\',
              '  --output-dir results/v3_expansion/batch4/blind_review_analysis', '```', '',
              '合表按 case_id/source_id/原文与改写 SHA-256 联结固定20例、三轴质量与4检测器3阈值翻转。缺失、重复、空白评分会拒绝，不会补造。', '',
              '最终验收记录见 `execution/verification/completion.json`，包括全项目测试、既有文件哈希保持及脱敏扫描。科研结论以结果归档中的实际数值为准。', '']
    save_text(AREA / 'batch4_results_summary.md', '\n'.join(lines))
    atomic_json(AREA / 'batch4_results_summary.json', {**provenance('batch4_completion_summary'),
                'status': 'statistics_complete_pending_final_integrity_checks', 'actual_corpus_size': 1200,
                'detector_scores': 4800, 'history_gate': ref(EXEC / 'history_gate_passed.json'),
                'statistics': ref(AREA / 'batch4_statistics.json'), 'report': ref(AREA / 'batch4_results_summary.md'),
                'quality_context': q, 'blind_review_ratings_received': False})


if __name__ == '__main__':
    main()
