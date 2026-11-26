"""Build the reader-facing review from saved mining JSON, not recalled numbers."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import OUT


def read(name):
    return json.loads((OUT / name).read_text())


def number(value):
    return f'{value:.6f}'


def interval(values, scale=1):
    return '[' + ', '.join(f'{v * scale:.4f}' for v in values) + ']'


def fraction(metric):
    return f"{metric['numerator']}/{metric['denominator']}"


def main():
    chunks, audit, transitions, profiles = [read(name + '.json') for name in
        ('chunk_aggregation_sensitivity', 'confounder_audit', 'transition_anatomy', 'false_positive_humans_profile')]
    verification, replay, tests = [read('verification/' + name + '.json') for name in ('deliverable_checks', 'local_replay', 'test_results')]
    lines = ['# Batch 1–2 审阅摘要', '',
             '本次研究分析仅重算已保存的分数与改写，无新增研究语料的生成、改写或检测推理。阈值保持0.5，使用严格 `>` 判定；没有改标签、筛样本、删除弱改写或按测试分数选择新方法。Batch 3 未启动。', '',
             '## 验收与边界', '',
             f"- 核对 {chunks['provenance']['actual_corpus_size']} 篇唯一原文、{chunks['provenance']['score_rows']} 条评分、{chunks['provenance']['rewrite_rows']} 条改写；三组各30篇。两种生成器共享同一组真人，不作重复独立样本。",
             f"- 字符加权复算的最大分数误差 {verification['weighted_score_max_abs_error']:g}，原分析指标与区间的最大误差 {verification['weighted_metric_max_abs_error']:g}。预测一致 {fraction(verification['weighted_prediction_agreement'])}；弃权状态也全部一致。",
             f"- 开始前指纹记录中的 {verification['preexisting_files_checked']} 个既有文件逐字节未变。核心源码、现有归档及SHA清单均未修改。",
             f"- 项目完整测试 {tests['project_suite']['passed']} passed，新增离线性质测试 {tests['mining_tests']['passed']} passed。按项目AGENTS要求完整测试包含既有模型组件的固定技术用例，确实会调用已有检测/改写模型，但不处理研究语料、不进入本次结果。分析脚本本身的模型导入/网络尝试均为0。",
             '- 配对变化使用类分层 paired bootstrap，4000次、seed0。FPR/Recall 附Wilson95%区间。所有区间均为单题、逐项描述，不是多重检验校正后的结论。边界bootstrap区间不表示总体风险为零。', '',
             '## WP1.1 截断敏感性', '',
             '下表比较首块与全文。FPR为真人误报数/真人数，Recall为AI检出数/AI数。每格同时保留弃权。', '',
             '|生成器|检测器|条件|首块FPR → 全文FPR|首块Recall → 全文Recall|首块AUROC → 全文AUROC|首块/全文弃权|',
             '|---|---|---|---|---|---|---|']
    for c in chunks['cells']:
        a, b = [c['strategies'][s] for s in ('first_chunk_only', 'char_weighted_mean')]
        lines.append('| ' + ' | '.join([c['generator'], 'Fast' if c['detector_index'] == 0 else 'HC3', c['condition'],
            fraction(a['fpr']) + ' → ' + fraction(b['fpr']), fraction(a['recall']) + ' → ' + fraction(b['recall']),
            number(a['auc']['estimate']) + ' → ' + number(b['auc']['estimate']),
            fraction(a['abstention_rate']) + ' / ' + fraction(b['abstention_rate'])]) + ' |')
    lines += ['', '首块−全文的关键配对区间（百分点或AUROC差）', '']
    for generator, d, attack, metric in [('qwen', 0, 0, 'recall'), ('qwen', 1, None, 'auc'), ('qwen', 1, 0, 'auc')]:
        c = next(c for c in chunks['cells'] if (c['generator'], c['detector_index'], c['attack_index']) == (generator, d, attack))
        m = c['first_minus_fulltext'][metric]
        scale = 100 if metric == 'recall' else 1
        lines.append(f"- {generator} / {'Fast' if d == 0 else 'HC3'} / {c['condition']} / {metric}，差值 {m['estimate'] * scale:.4f}，95% CI {interval(m['paired_bootstrap_95'], scale)}。")
    lines += ['', '其余完整四策略表见 `chunk_aggregation_summary.md`。首块模拟的是已归档的第一个≤512-token分块，不保证恰好512。这里只描述敏感性，不依据测试效果改选聚合器。分块位置中位数/IQR见主JSON，后续块并非独立作文样本。', '',
              '## WP1.2 同题仍留下的表层差异', '',
              '|特征|Human 中位数 [Q1,Q3]|Qwen 中位数 [Q1,Q3]|Mistral 中位数 [Q1,Q3]|',
              '|---|---|---|---|']
    for feature, item in audit['distributions'].items():
        row = [feature]
        for group in ('Human', 'Qwen', 'Mistral'):
            m = item['groups'][group]
            row.append(f"{m['median']:.4f} [{m['q1']:.4f}, {m['q3']:.4f}]")
        lines.append('| ' + ' | '.join(row) + ' |')
    lines += ['', '全部组内Spearman与两两直方图重叠系数、特征精确定义见 `confounder_audit.json`。重叠系数依赖分箱，AI合并组相关可能混入生成器差异。以下不是因果效应。', '']
    for group, detector, feature in [('Human', 'fast_detect_gpt_fulltext_charmean', 'mean_sentence_words'),
                                      ('Qwen', 'hc3_roberta_fulltext_charmean', 'word_count'),
                                      ('Mistral', 'hc3_roberta_fulltext_charmean', 'chunk_count_hc3')]:
        r = next(r for r in audit['correlations'] if (r['group'], r['detector'], r['feature']) == (group, detector, feature))
        lines.append(f"- {group} / {detector}，{feature} 与原分数的 Spearman ρ={r['spearman_rho']:.4f}，n={r['n']}。")
    lines += ['', 'Fast误判真人的逐篇剖面（分位点是各组经验分布的midrank百分位）', '',
              '|source|row_id|词数|词数在Human/Qwen/Mistral组百分位|句长CV在Human/Qwen/Mistral组百分位|',
              '|---|---|---|---|---|']
    for r in profiles['profiles']:
        percentiles = [' / '.join(f"{r['empirical_percentiles'][f][g]:.2f}" for g in ('Human', 'Qwen', 'Mistral')) for f in ('word_count', 'sentence_words_cv')]
        lines.append(f"|{r['source']}|{r['row_id']}|{r['features']['word_count']}|{percentiles[0]}|{percentiles[1]}|")
    lines += ['', '这些误判真人并不统一呈现Qwen那样的长度与句长规律，不能简单归结为“像AI所以被误判”。字符拼写异常代理在三组中位数均为零，分辨力有限，而且会漏掉常见错拼并误伤专名；本次不据此判断实际拼写是否规范，也不声称误判存在显著的拼写机制。', '',
              '## WP1.3 双向翻转与弱改写', '',
              '|生成器|检测器|改写|TP→TP|TP→FN (Lost)|FN→TP (Recovered)|FN→FN|',
              '|---|---|---|---|---|---|---|']
    for c in transitions['cells']:
        values = [str(c['matrix'][s]['rate_of_all_ai']['numerator']) for s in ('TP->TP', 'TP->FN', 'FN->TP', 'FN->FN')]
        lines.append('| ' + ' | '.join([c['generator'], 'Fast' if c['detector_index'] == 0 else 'HC3', c['attack'], *values]) + ' |')
    lines += ['', '各行分母30；所有转移比例及条件Lost/Recovered率的分子分母与Wilson区间在JSON中，配对净变化另附bootstrap区间。', '',
              '|Qwen指令改写事后层|检测器|n|Δscore中位数|范围|Lost|Recovered|',
              '|---|---|---|---|---|---|---|']
    for c in transitions['cells']:
        for s in c['qwen_instruction_posthoc_strata'] or []:
            delta = s['delta_score']
            lines.append('| ' + ' | '.join([s['stratum'], 'Fast' if c['detector_index'] == 0 else 'HC3', str(s['n']), number(delta['median']),
                interval([delta['min'], delta['max']]), fraction(s['flips']['TP->FN']), fraction(s['flips']['FN->TP'])]) + ' |')
    lines += ['', '这属于“事后诊断分层，非预注册疗效检验”。format_only 指移除字面量 `**` 后空白分词序列一致，不代表字节相同。非格式改写也不代表合格保义改写。', '',
              f"案例已导出 {len(transitions['cases'])} 篇，含所需全部反向检出、按row_id选取的正向漏检、两种Qwen案例和全部Fast误判真人。见 `case_study_excerpts.md` 与 `transition_anatomy.json`。原文/改写哈希、分块原分数及加权总分可回到归档逐条核对。", '',
              '## WP1.4 图表', '',
              '- `figures/fig2_score_distributions.png` 与 `.pdf`，分数分布、冻结阈值与HC3-Qwen排序间隙。',
              '- `figures/fig3_transitions_and_edit_intensity.png` 与 `.pdf`，Lost/Recovered与编辑强度。',
              '- `figures/fig4_truncation_vs_fulltext.png` 与 `.pdf`，首块与全文FPR/Recall。',
              '- PNG为300DPI，PDF为矢量图。各图输入/输出SHA-256见 `figure_manifest.json`，数据映射见 `figure_sources.json`。', '',
              '## WP1.5 本地完成项与待验收项', '',
              f"- 本机 {replay['local_runtime']['os']} / Python {replay['local_runtime']['python']} 已实际执行离线wheel安装及 `python -I -S trial.py`。复算 {replay['receipt_fields']['comparison']['numeric_values_checked']} 个数值，最大差 {replay['receipt_fields']['comparison']['max_absolute_difference']:g}，离散状态完全一致。该复算不是新增模型推理，也不是新的外部用户试用。",
              '- CI稿件放在 `.github/workflows/replay-ci.yml`（相对此目录），未写入仓库根`.github/`，遵守本次全部新增文件的目录限制。含Ubuntu/macOS与Python3.10/3.12四组合。没有推送或远端运行，不能宣称跨平台CI已绿灯。此项远端验收仍待维护者启用。',
              '- 新候选增量包的JSON/MD脱敏扫描见 `verification/sanitization.json` 与 `verification/package_sanitization.json`。原历史演示包含既有本地路径，不在本次增量公开候选中，也未篡改原包以消除这些路径。', '',
              '## 复算入口', '',
              '在仓库根运行。前三项与检查器只需Python标准库及仓库本身的标准库指标代码，已以`-I -S`验证。', '',
              '```sh',
              '.venv/bin/python -I -S results/v3_mining/scripts/analyze_chunk_aggregation.py',
              '.venv/bin/python -I -S results/v3_mining/scripts/audit_surface_confounders.py',
              '.venv/bin/python -I -S results/v3_mining/scripts/extract_transition_cases.py',
              '.venv/bin/python results/v3_mining/scripts/plot_diagnostic_figures.py',
              '.venv/bin/python results/v3_mining/scripts/run_replay_check.py',
              '.venv/bin/python results/v3_mining/scripts/check_public_sanitization.py results/v3_mining --output results/v3_mining/verification/sanitization.json',
              '```', '',
              '绘图需可用的Matplotlib与NumPy，实际版本记录在图表清单。本次复用已有本地绘图依赖，未下载模型、语料或新依赖。独立图表检查使用本机Poppler。脚本校验演示包与所有清单哈希，保留全部样本。', '',
              '**下一步等待审阅确认。未创建或执行Batch 3新增推理任务。**', '']
    (OUT / 'review_summary.md').write_text('\n'.join(lines), encoding='utf-8')
    print('review_summary.md written')


if __name__ == '__main__':
    main()
