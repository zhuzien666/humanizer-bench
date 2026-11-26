"""Test receipts, frozen-threshold report and final preflight-only evidence seal."""
import re
from pathlib import Path
from b4_common import ROOT, OUT, AREA, canonical, jsonl, provenance, read_json, ref, sha, sha_bytes, write_json
from b4_contract import freeze_thresholds, operating_point


def main():
    registry_path = OUT / 'registrations/v3_batch4_registration.json'
    registration = read_json(registry_path)
    assert registration['execution_authorized'] is False and registration['test_scores_computed_now'] == 0
    for item in registration['frozen_files']:
        assert sha(ROOT / item['path']) == item['sha256'], item['path']
    baseline = read_json(AREA / 'verification/preexisting_research_files.json')
    assert all(sha(ROOT / item['path']) == item['sha256'] for item in baseline['files'])
    cached_count = 0
    for spec in read_json(AREA / 'legacy_cached_assets.json').values():
        snapshot = Path.home() / '.cache/huggingface/hub' / ('models--' + spec['model_id'].replace('/', '--')) / 'snapshots' / spec['revision']
        for item in spec['files']:
            assert sha(snapshot / item['filename']) == item['sha256']
            cached_count += 1
    logs = {key: AREA / 'verification' / filename for key, filename in (
        ('project', 'project_tests_after.log'), ('legacy_contracts', 'legacy_contracts_after.log'),
        ('batch4_contracts', 'batch4_contracts_after.log'))}
    test_counts = {'project': int(re.search(r'(\d+) passed', logs['project'].read_text()).group(1))}
    for key in ('legacy_contracts', 'batch4_contracts'):
        content = logs[key].read_text()
        assert '\nOK\n' in content
        test_counts[key] = int(re.search(r'Ran (\d+) tests', content).group(1))
    assert test_counts['project'] >= 423 and test_counts['legacy_contracts'] >= 17 and test_counts['batch4_contracts'] >= 9
    rows = jsonl(AREA / 'development_scores240.jsonl')
    assert len(rows) == 240 and len({(r['identity']['detector_key'], r['identity']['sample_id']) for r in rows}) == 240
    threshold_file = read_json(AREA / 'frozen_thresholds.json')
    for key in ('fast', 'hc3', 'radar', 'desklib'):
        selected = [r for r in rows if r['identity']['detector_key'] == key]
        for row in selected:
            assert row['record_sha256'] == sha_bytes(canonical({k: v for k, v in row.items() if k != 'record_sha256'}))
            assert row['identity']['task_id'] == 'asap2:23337' and row['identity']['label'] == 0
        scores = [r['score'] for r in selected]
        points = {name: operating_point(scores, tau) for name, tau in freeze_thresholds(scores).items()}
        assert points == registration['thresholds'][key] == threshold_file['detectors'][key]['points']
    budget = read_json(AREA / 'time_and_memory_budget.json')
    hardware = read_json(OUT / 'preflight/device.json')
    assert hardware['physical_memory_bytes'] == 16 * 1024 ** 3
    lines = ['# Batch 4 第一步完成摘要', '',
             '**仅完成检测器Preflight和开发集标定。尚未评分任何测试集文本，正式注册 execution_authorized=false。**', '',
             '## 新增检测器与可行性', '',
             '新检测器均在本机Apple M5、16GiB统一内存上以CPU float32、4线程运行，一次只加载一个检测器。峰值RSS是进程驻留内存，不是独立显存，也不是整机内存占用。', '',
             '| 检测器 | 精确revision | 3篇冒烟耗时（秒） | 冒烟峰值RSS | 60篇阶段峰值RSS | 1200篇点估计 |',
             '|---|---|---|---:|---:|---:|']
    for key, display in (('radar', 'RADAR / RoBERTa-large'), ('desklib', 'Desklib / DeBERTa-v3-large')):
        b = budget['detectors'][key]
        smoke = b['smoke']
        spec = registration['detectors'][key]
        timing = ' / '.join(f'{t:.3f}' for t in smoke['document_seconds'])
        lines.append(f'| {display} | `{spec["revision"]}` | {timing} | {smoke["peak_process_rss_gib"]:.2f}GiB | {b["peak_calibration_process_rss_gib"]:.2f}GiB | {b["test1200_point_seconds"]/60:.1f}分钟 |')
    lines += ['',
              '冒烟耗时不含单独记录的模型加载，第一篇含首次内核开销；全量预算按60篇开发集实测平均全文耗时乘1200，再加一次加载。只作开发集长度等价预算，未用测试集得分或测试集分词耗时拟合。', '',
              'Binoculars原始实现默认使用经典Falcon-7B / Falcon-7B-Instruct。已冻结其代码及权重revision，并核查本机MLX-LM0.32.2：经典`falcon`模块不存在，也无架构重映射。检索到的Falcon3/Mamba/H1不能冒充原始配对；本轮不另做移植或下载双BF16大权重。假想4-bit模型对的体积不能当作实测可运行结论。这是当前安装栈的原生模型对门禁失败，不是宣称任何量化Binoculars方案都不可能。', '',
              '按预先允许的备选路线，采用Desklib。它与RADAR在骨干/分类头/训练路线方面不同，但两者均为监督分类器，不能声称引入了Binoculars的双模型零样本路线。模型选择在新开发分数出现前已冻结。RADAR模型卡声明非商用限制，当前仅本地科研使用；Desklib声明MIT许可。', '',
              '## 开发集冻结阈值', '',
              '仅使用task23337的60篇固定真人作文。令S_(1)≤…≤S_(60)为**全文字符加权分数**的升序排列，strict取S_(60)，fpr05取S_(57)，不插值、不外推1%FPR、不抖动同分。判AI当且仅当 score!=0.5 且 score>τ；0.5在任何阈值下都保持弃权，仍在60篇分母内。', '',
              '| 检测器 | default_0.5 | 默认FPR | cal_fpr_strict | strict FPR | cal_fpr05 | fpr05 FPR | 弃权 |',
              '|---|---:|---:|---:|---:|---:|---:|---:|']
    for key in ('fast', 'hc3', 'radar', 'desklib'):
        p = registration['thresholds'][key]
        lines.append(f'| {key} | 0.5 | {p["default_0.5"]["fpr"]["numerator"]}/60 | {p["cal_fpr_strict"]["threshold"]:.10g} | {p["cal_fpr_strict"]["fpr"]["numerator"]}/60 | {p["cal_fpr05"]["threshold"]:.10g} | {p["cal_fpr05"]["fpr"]["numerator"]}/60 | {p["default_0.5"]["abstention_rate"]["numerator"]}/60 |')
    strict_ci = registration['thresholds']['fast']['cal_fpr_strict']['fpr']['wilson95']
    five_ci = registration['thresholds']['fast']['cal_fpr05']['fpr']['wilson95']
    lines += ['',
              f'表中FPR为实际计数，弃权率与阈值无关，统一列出。各点完整Wilson95%区间、排序分数和精确float/hex均保存在JSON。0/60的Wilson95%上界约{strict_ci[1]*100:.2f}%，3/60的区间约[{five_ci[0]*100:.2f}%,{five_ci[1]*100:.2f}%]，不能把训练内工作点当作总体FPR保证。', '',
              '表内阈值仅为显示舍入；执行必须读取注册JSON完整浮点值。Fast原始criterion cutoff -0.3237347833091946及全部历史评分数学保持不变，标定只改变全文分数上的最终工作点。HC3的开发阈值低于0.5也不改变0.5弃权约定。本轮不估计AI召回或测试集表现。', '',
              '## 全量评分预算与重合复算计划', '',
              '| 检测器 | 1200篇点估计 | 规划范围 |', '|---|---:|---:|']
    for key, b in budget['detectors'].items():
        lo, hi = b['test1200_planning_range_seconds']
        lines.append(f'| {key} | {b["test1200_point_seconds"]/60:.1f}分钟 | {lo/60:.1f}–{hi/60:.1f}分钟 |')
    lo, hi = budget['sequential_total_planning_range_seconds']
    lines += ['',
              f'四模型顺序运行、每模型1200篇（共4800条全文分数）点估计 **{budget["sequential_total_point_seconds"]/60:.1f}分钟**，规划范围 **{lo/60:.1f}–{hi/60:.1f}分钟**，不是置信区间或保证。三档阈值只需对同一批分数离线应用，不增加模型推理。范围按0.5–2倍开发等价耗时，未包含后续统计分析/导出。', '',
              '已锁定1200篇测试文本，每题600篇（60真人+180clean AI+180merge+180v2b），未筛选或去重。与旧30篇子集核对了150个唯一输入的真实文本哈希。获准后先复算Fast/HC3这150篇，共300个唯一新分数，对齐480条历史clean/merge归档行；同一真人在旧视图中的重复出现不算独立样本。检查math.isclose(rel_tol=1e-12,abs_tol=1e-12)，并要求默认0.5决策/弃权、分块及neutral fraction一致。不一致即停，不能重置历史基线。通过后复用检查点，继续剩余文本。当前只做了输入哈希重合检查，尚未读取旧分数做新值比较。', '',
              '## 技术修复与验证', '',
              '- 保留了RADAR首篇计算后、加载元数据set无法存JSON的失败证据。另立元数据补充记录，只把set变为有序列表；相同首篇技术复核分数差为0，未按分数挑选输出。',
              '- Desklib原发布包装器面向Transformers4.48.2；本机5.20.2需用post_init建立加载生命周期。另立补充记录，保持同一权重、参数路径、masked mean/linear/sigmoid，要求所有权重无缺失/异常/形状不匹配。该加载失败发生在任何Desklib开发集前向之前。',
              '- 最终240条不同的开发文档分数中，6条冒烟结果复用在60篇内。另保留1次RADAR未提交序列化失败的前向结果；没有额外样本、检测器替换、测试集评分或选择性重跑。',
              f'- 运行后项目测试{test_counts["project"]}项通过，既有扩展检查{test_counts["legacy_contracts"]}项通过，Batch4新增契约检查{test_counts["batch4_contracts"]}项通过。',
              f'- 再核对{len(baseline["files"])}个既存科研文件及{cached_count}个旧检测器缓存资产，未发现字节改动。Batch3归档/清单、旧注册和定稿图均未修改；不回写OS目录元数据。',
              '- 新得分、阈值与报告扫描本地绝对路径及凭据标记；模型原始资产、参考源代码及内部技术日志不作为对外脱敏结果。不声称自动完成来源作文的一般人名去标识化，原文保持冻结字节。', '',
              '## 审阅文件', '',
              '- [正式测试预注册（execution_authorized=false）](../registrations/v3_batch4_registration.json)',
              '- [精确阈值与60篇排序分数](frozen_thresholds.json)',
              '- [1200篇测试输入清单](test1200_manifest.jsonl)',
              '- [历史重合与复算计划](legacy_overlap_plan.json)',
              '- [实测内存与时间预算](time_and_memory_budget.json)', '',
              '**现在停下，等待全量测试评分与最终分析授权。远端CI未启用，不push、不PR。**']
    report_path = AREA / 'preflight_report.md'
    with report_path.open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')
    summary_path = AREA / 'preflight_summary.json'
    write_json(summary_path, {**provenance('batch4_preflight_complete_waiting_test_authorization'),
                'status': 'completed_development_only', 'execution_authorized': False,
                'registration': ref(registry_path), 'report': ref(report_path),
                'developer_document_scores': 240, 'additional_retained_radar_failed_serialization_forward': 1,
                'test_document_scores': 0, 'thresholds': registration['thresholds'],
                'detector_time_memory_budget': ref(AREA / 'time_and_memory_budget.json'),
                'tests': test_counts, 'test_logs': {k: ref(v) for k, v in logs.items()},
                'preserved_research_files_checked': len(baseline['files']), 'preservation_changes': [],
                'old_detector_cache_files_checked': cached_count, 'historical_numeric_replay_performed': False})
    artifacts = []
    warnings = []
    scanned = 0
    new_registrations = sorted((OUT / 'registrations').glob('v3_batch4*.json'))
    for path in sorted(AREA.rglob('*')) + new_registrations:
        if not path.is_file() or path.name == '.DS_Store' or path.suffix in ('.log', '.tmp', '.part') or '__pycache__' in path.parts or 'download_ranges' in path.parts:
            continue
        artifacts.append(ref(path))
        relative = path.relative_to(AREA) if path.is_relative_to(AREA) else None
        raw_reference = relative is not None and relative.parts[0] in ('models', 'references')
        if path.suffix in ('.json', '.jsonl', '.md', '.csv') and not raw_reference:
            text = path.read_text(encoding='utf-8')
            if any(term in text for term in ('/Users/', '/private/', 'Bearer ', 'CLAUDE_CODE_OAUTH_TOKEN=')):
                warnings.append(path.relative_to(ROOT).as_posix())
            scanned += 1
    assert not warnings, warnings
    manifest = AREA / 'verification/final_artifact_manifest.json'
    write_json(manifest, {**provenance('batch4_preflight_closed_public_artifact_seal'), 'status': 'passed',
                'artifacts': artifacts, 'public_evidence_files_scanned': scanned, 'sanitization_warnings': warnings,
                'scope': 'Scores, model blobs, source/code, frozen thresholds and registrations hashed. Internal logs, download scratch and OS/bytecode excluded. Only new result JSON/JSONL/MD/CSV scanned for local paths/credential markers; raw third-party references/assets excluded.'})
    assert all(sha(ROOT / item['path']) == item['sha256'] for item in artifacts)
    write_json(AREA / 'verification/completion.json', {
        **provenance('batch4_development_preflight_acceptance'), 'status': 'passed_waiting_user_test_authorization',
        'execution_authorized': False, 'test_scores_computed': 0,
        'registration': ref(registry_path), 'summary': ref(summary_path), 'artifact_manifest': ref(manifest),
        'preexisting_research_changes': [], 'sanitization_warnings': [], 'tests': test_counts})
    print('Batch4 preflight complete:240 developer scores,0 test scores;',len(artifacts),'artifact hashes;sanitization0;execution_authorized=false')


if __name__ == '__main__':
    main()
