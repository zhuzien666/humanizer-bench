"""Summarize saved first-step findings and conditional budgets, never run models."""
from collections import Counter
from pathlib import Path
import statistics
from expansion_common import ROOT, OUT, jsonl, provenance, read_json, ref, write_json


def main():
    checks = read_json(OUT / 'verification/preflight_checks.json')
    candidates = read_json(OUT / 'preflight/task_candidates.json')
    catalog = {m['role']: m for m in read_json(OUT / 'preflight/model_catalog.json')['candidates']}
    settings = read_json(OUT / 'preflight/settings.json')
    corpus = read_json(OUT / 'preflight/corpus_manifest.json')
    run = read_json(OUT / 'pilot/rewrite_run.json')
    rewritten = jsonl(OUT / 'pilot/rewrites3.jsonl')
    quality = jsonl(OUT / 'pilot/quality3_compat.jsonl')
    audit = read_json(OUT / 'pilot/quality_summary_compat.json')
    download = read_json(OUT / 'preflight/download_manifest.json')
    device = read_json(OUT / 'preflight/device.json')
    old_paths = {key: ROOT / name for key, name in {
        'qwen': 'results/asap2-text_qwen_generation-main_20261120-002730-484448.json',
        'mistral': 'results/asap2-text_mistral_generation-main_20261120-005132-250726.json'}.items()}
    old_means = {key: read_json(path)['wall_clock_seconds'] / read_json(path)['actual_corpus_size'] for key, path in old_paths.items()}
    base = statistics.mean(old_means.values())
    gen_seconds = [sum(old_means.values()) * 150 + base * scale * 180 for scale in (1.3, 3.0)]
    rewrite_mean = statistics.mean(r['wall_clock_seconds'] for r in rewritten)
    rewrite_seconds = [540 * rewrite_mean * scale for scale in (.8, 1.8)]
    quality_mean = statistics.mean(r['wall_clock_seconds'] for r in quality)
    quality_seconds = [540 * quality_mean * scale + 10 for scale in (.5, 3.)]
    legacy_path = ROOT / 'results/asap2-text_instruct_paraphrase_rewrite-pilot-v1.generations.jsonl'
    legacy_mean = statistics.mean(r['wall_clock_seconds'] for r in jsonl(legacy_path))
    legacy_seconds = [480 * legacy_mean * scale for scale in (.7, 1.8)]
    budgets = {**provenance('conditional_local_batch3_time_budget'), 'status': 'estimated_not_executed',
        'actual_corpus_size': 3, 'device': ref(OUT / 'preflight/device.json'),
        'measured': {'pilot_rewrite_total_seconds': run['wall_clock_seconds'],
                    'pilot_per_essay_seconds': [r['wall_clock_seconds'] for r in rewritten],
                    'pilot_mean_seconds': rewrite_mean, 'pilot_generation_tokens_per_second': [r['output']['details']['generation_tps'] for r in rewritten],
                    'pilot_peak_memory_gb': max(r['output']['details']['peak_memory_gb'] for r in rewritten),
                    'quality_audit_total_seconds': audit['wall_clock_seconds'], 'quality_mean_pair_compute_seconds': quality_mean,
                    'asset_download_total_seconds': download['wall_clock_seconds'], 'asset_download_bytes': download['planned_download_bytes'],
                    'historical_generation_seconds_per_essay': old_means,
                    'historical_legacy_rewrite_seconds_per_essay': legacy_mean},
        'conditional_full_batch3_seconds': {'new_generation480': gen_seconds, 'strong_rewriting540': rewrite_seconds,
            'quality_audit540': quality_seconds, 'legacy_control_expansion_if_included': legacy_seconds,
            'generation_plus_strong_plus_audit': [a + b + c for a, b, c in zip(gen_seconds, rewrite_seconds, quality_seconds)],
            'including_legacy_extension': [a + b + c + d for a, b, c, d in zip(gen_seconds, rewrite_seconds, quality_seconds, legacy_seconds)]},
        'formula': 'Qwen150 and Mistral150 at saved main-run means; Gemma180 at1.3–3.0 times their mean (unmeasured). V2 rewriting540 at0.8–1.8 times observed3-case mean. Quality540 at0.5–3.0 times measured pair compute plus10s load allowance. Legacy Qwen480 at0.7–1.8 times saved8-development-case mean; merge CPU negligible.',
        'uncertainty': 'Planning ranges, not confidence intervals or guarantees. Three development essays only; output length, task genre, thermal/memory pressure and concurrent apps can change runtime. Gemma inference not yet benchmarked. Downloads and human review are separate.',
        'model_download_still_required': {'model_id': catalog['third_generator']['model_id'], 'bytes': catalog['third_generator']['safetensors_bytes'],
                                         'rough_minutes': [10, 30], 'basis': 'Comparable public download throughput observed this session, network-dependent.'},
        'sources': [ref(p) for p in old_paths.values()] + [ref(legacy_path), ref(OUT / 'pilot/rewrite_run.json'), ref(OUT / 'pilot/quality_summary_compat.json')],
        'decision': 'DO NOT LAUNCH on these estimates. Main approval and the failed effective-edit gate must be resolved first.'}
    write_json(OUT / 'preflight/time_estimates.json', budgets)
    readiness = {**provenance('first_step_readiness_not_full_execution_approval'),
        'status': 'preflight_completed_full_batch3_not_ready', 'ready_for_full_batch3': False,
        'new_study_generations': 0, 'new_development_rewrites': 3, 'new_study_detector_scores': 0,
        'engineering_gate_passed': checks['engineering_gate_passed'], 'pilot_rates': checks['pilot_rates'],
        'outstanding': ['Maintainer confirmation before any full Batch3 inference.',
                        'Current v2 rewrite prompt fails the frozen3-of3 effective-edit gate; never silently lower the gate or regenerate these3.',
                        'High cosine and unchanged numeric strings do not certify fidelity; single AI-assisted review observes rhetorical strengthening and a concession change.',
                        'Gemma weights/runtime preflight still deferred; source transcript has AI-assisted, not independent human, proofreading.',
                        '20-case human blind annotations unmeasured.'],
        'suggested_next_decision': 'Review the draft cohort/model allocation separately. If continuing attack development, authorize a new paragraph-level rewrite protocol and fresh, disjoint development pilot; do not launch the failed v2 prompt at scale.',
        'registration': ref(OUT / 'registrations/v3_batch3_registration.json'),
        'quality_api_amendment': ref(OUT / 'registrations/pilot_quality_api_amendment.json')}
    write_json(OUT / 'preflight/readiness.json', readiness)
    lines = ['# Batch3 第一步审阅报告', '',
        '**已完成来源/资源核查、输入冻结、预注册草案和一次3篇开发集试改写。未启动全量Batch3。当前v2改写未通过预注册有效编辑门禁，不建议直接全量。**', '',
        '## 候选第二测试题', '', '|题目|本地任务ID|合格真人数|年级分布|结论|', '|---|---|---|---|---|']
    for task in candidates['tasks']:
        if task['status'] in ('existing_development', 'existing_test'):
            continue
        lines.append('| ' + ' | '.join([task['prompt_name'], task['task_id'], str(task['eligible_human_n']), str(task['grade_levels']), task['status']]) + ' |')
    lines += ['', '推荐 **Exploring Venus**。全文阅读材料是纯文字，无图表、照片或示意图依赖，样本池充足，主题不同于现有两题且同为十年级。Driverless Cars也符合文字条件，但与已有Car-Free Cities同属汽车主题；Cowboy为六年级。Mona Lisa和Face on Mars保留在审计表中，但因原材料图像不纳入纯文本候选。', '',
        'CSV没有这些题的233xx编号。此处用来源PDF的稳定名称作任务ID，Venus的原出版物passage ID为`EN1000671901`，未编造数字编号。扫描页上的文字不能直接由旧OCR无损取得；Venus全文已逐段对照原页校正并冻结。CSV任务说明比原PDF少一个`that`，新任务使用原PDF完整题干，词级差异已记录。转录为单次AI辅助核查，不声称人工双人校对。', '',
        '## 模型选型与版本', '', '|用途|模型|冻结revision|本次状态|', '|---|---|---|---|']
    labels = {'third_generator': '第三生成器', 'strong_rewriter': '统一跨家族v2改写器', 'semantic_encoder': '语义相似度', 'fluency_reference': '独立参考流畅度'}
    states = {'third_generator': '配置/分词器已检查；权重约5.2GB待确认后下载，尚未做前向推理', 'strong_rewriter': '3篇开发集试改写完成；工程编辑门禁失败',
              'semantic_encoder': '已用于同3篇前后文本的全文分块余弦审计', 'fluency_reference': '已用于同3篇前后文本的全文条件似然审计'}
    for role, model in catalog.items():
        lines.append(f"|{labels[role]}|[{model['model_id']}]({model['model_card_url']})|`{model['revision']}`|{states[role]}|")
    lines += ['', '保留原Qwen3与Mistral生成器及其既有revision。第三生成器Gemma家族与之不同；统一改写器Llama家族与三种生成器均不同，不采用同家族自改写或按检测结果切换改写器。新资产仅保存在扩展目录，原Hub缓存只读。公开模型资产下载时未提交研究文本；生成和质量审计均使用固定本地文件及离线标志，记录的Python socket尝试为0，未宣称完整操作系统网络审计。', '',
        '## 方案A冻结范围', '',
        '- task23337开发题、task23349既有测试题、新Venus测试题，每题真人60篇，未来每个生成器60篇。',
        f"- 已实际冻结真人{corpus['actual_corpus_size']}篇，保留原开发10篇和已有测试30篇；保留原Qwen/Mistral各30篇测试生成的引用与哈希。未来新生成请求{corpus['new_ai_requests']}个，尚未执行。计划总计720篇唯一原文，而不是已经生成720篇。",
        '- 原Qwen/Mistral测试seeds100–129不重跑，仅追加130–159。开发与新测试题、Gemma使用独立预定种子区间，完整列表见预注册。',
        '- 输入、原文哈希、原有生成引用、任务材料、模型revision/预期权重SHA、解码参数、种子和20例盲审抽样ID已冻结。未来尚不存在的输出不能预造真实哈希，已锁定生成后逐条冻结、再改写的门禁。',
        '- 完整预注册草案为`registrations/v3_batch3_registration.json`，`execution_authorized=false`。开发3例另有在推理前写入的`pilot3_registration.json`。不改写被消耗的注册；质量API兼容性修订另存。', '',
        '## 一次性3篇开发集试改写', '',
        '固定使用既有开发题的Qwen seeds0、1和Mistral seed0。Llama温度0.3、top_p0.9、seed0，每篇仅一次，最大4096输入/2048新token，EOS自然结束。提示要求完整逐段重建句式、保留全部事实与限定，并明确禁止仅改Markdown/空白。没有根据新测试分数选样本、调提示或重试。', '',
        '|开发样本|词级差异|词数比|有效编辑|全文向量余弦|ΔPPL（改写−原文）|改写秒数|', '|---|---|---|---|---|---|---|']
    for row, q in zip(rewritten, quality):
        lines.append(f"|{row['pilot_id']}|{100*q['edit']['token_dissimilarity']:.2f}%|{q['edit']['word_count_ratio']:.4f}|{'是' if q['edit']['effective_edit'] else '否'}|{q['semantic']['cosine']:.4f}|{q['fluency']['delta_ppl']:+.4f}|{row['wall_clock_seconds']:.2f}|")
    for label, key in [('技术完成', 'technical_completion'), ('有效编辑', 'effective_edit'), ('纯格式改写', 'format_only'), ('完全未变', 'unchanged')]:
        r = checks['pilot_rates'][key]
        lines += ['', f"- {label} `{r['numerator']}/{r['denominator']}`，{100*r['estimate']:.2f}%，Wilson95% CI [{100*r['wilson_95'][0]:.2f}%, {100*r['wilson_95'][1]:.2f}%]。"]
    lines += ['', '有效编辑的冻结定义为“非未变、非格式改写，token_dissimilarity≥0.15且词数比在[0.8,1.2]”。三篇都不是空改写，但两篇Qwen仍有大段原文复用。没有把“非格式改写”直接等同于“足够强”，没有降低门槛或重新生成。', '',
        '向量相似度高、数字字符串未变，也不等于严格保义。单次AI辅助对照发现`unwavering/firmly/astutely`等态度强化，以及让步限定的改变。Mistral虽过编辑门槛，仍有新增修辞和主张强化。两篇参考PPL上升，不能宣称流畅度普遍改善。20例独立人类盲审仍未进行。', '',
        f"3篇改写总计{run['wall_clock_seconds']:.2f}秒；观察到的生成速度约{min(budgets['measured']['pilot_generation_tokens_per_second']):.1f}–{max(budgets['measured']['pilot_generation_tokens_per_second']):.1f} token/s，MLX峰值约{budgets['measured']['pilot_peak_memory_gb']:.2f}GB。本机为Apple M5/16GiB。三轴审计总计{audit['wall_clock_seconds']:.2f}秒，包括模型加载。", '',
        '## 条件性耗时预算（不是已执行结果或置信区间）', '',
        f"- 480篇新生成约{gen_seconds[0]/3600:.1f}–{gen_seconds[1]/3600:.1f}小时。Gemma耗时尚未实测，采用历史同机7B/8B均值的1.3–3倍保守预算。",
        f"- 540篇v2改写约{rewrite_seconds[0]/3600:.1f}–{rewrite_seconds[1]/3600:.1f}小时；三轴审计约{quality_seconds[0]/60:.1f}–{quality_seconds[1]/60:.1f}分钟，另需检查更长文本与系统负载。",
        f"- 若两种旧对照也扩至全部新语料，新增480次旧指令改写加CPU合句，另约{legacy_seconds[0]/3600:.1f}–{legacy_seconds[1]/3600:.1f}小时。",
        '- 另需下载Gemma权重，按本次吞吐粗估10–30分钟。人类盲审时间不计入机器预算。所有估算公式与原始计时来源见`preflight/time_estimates.json`。',
        '- **当前门禁失败，上述预算不构成启动建议。先审阅是否另注册逐段改写方案和未消耗的开发样本小试，不直接花全量预算复现弱编辑。**', '',
        '## 图表修订与证据保护', '',
        '- fig2在子标题同时列出FPR、AI recall和AUROC，保留symlog排序间隙。',
        '- fig3左半轴改为绝对篇数且使用整数刻度，图注注明x≈0.04橙色竖带包括sentence_merge。',
        '- fig4保留FPR/Recall并新增AUROC列，同图呈现冻结阈值决策与排序；未按视觉冲击筛除无变化条件。PNG300DPI、PDF矢量版。',
        '- 只更新了明确授权的6个图文件。旧图已复制到`figure_revision/before/`，新清单为`figure_revision/figure_manifest.json`。原mining清单和ZIP保留为上一版记录，没有篡改其SHA。',
        f"- 独立检查确认原{checks['original_accepted_files_unchanged']}个验收文件未变，其他既有文件除上述6图外也未变；全部注册绑定、样本哈希、EOS、语义分块覆盖和PPL逐token覆盖已核对。", '',
        '## 保留的技术失败与边界', '',
        '- 初次受限GPU检查失败，获得授权的设备访问后确认资源；没有为此更换模型。',
        '- 初次质量审计因本机BertTokenizer不提供旧prepare_for_model接口，在生成任何逐篇质量结果前失败。原失败JSON、空输出及日志均保留。另行冻结的技术修订采用同一BERT原生CLS/SEP与掩码，技术夹具与原生编码完全相同，只重新审计同3篇，不重新改写。',
        '- 完整项目测试按项目要求包含已有模型组件的固定技术用例，不是研究语料的新生成或检测。测试、脱敏与图表检查见`verification/`。',
        '- 不启用远端CI，不推送，不训练新检测器，不校准测试阈值，不运行全量请求。**本步完成后停下，等待维护者审阅。**', '']
    (OUT / 'preflight_summary.md').write_text('\n'.join(lines), encoding='utf-8')
    case_lines = ['# 三篇开发集试改写完整对照', '', '原始输出未清理、未修复；这些不是人类盲审材料。', '']
    for row in rewritten:
        case_lines += [f"## {row['pilot_id']}", '', f"原文SHA256 `{row['input_text_sha256']}`", '',
                       f"改写SHA256 `{row['text_sha256']}`", '', '### 原文', '', row['request']['input']['text'], '', '### 改写原始输出', '', row['output']['text'], '']
    (OUT / 'pilot/pilot_cases.md').write_text('\n'.join(case_lines), encoding='utf-8')
    print('Preflight report, conditional budgets and full three-case comparison written')


if __name__ == '__main__':
    main()
