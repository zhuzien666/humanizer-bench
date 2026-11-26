"""Local review-only bundle. Existing evidence is never edited or regenerated."""
from pathlib import Path
import csv
import hashlib
import json
import re
import statistics
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts'))
from b4x_common import ROOT, OUT, AREA, EXEC, BASE, AUTH, atomic_json, provenance, read_json, ref, sha
from b4x_stats import proportion


def main():
    # Check every previously protected file and the complete Batch4 result seal.
    baseline = read_json(EXEC / 'verification/preexisting_files.json')['files']
    previous_seal = read_json(EXEC / 'verification/artifact_manifest.json')['files']
    changed = [r['path'] for r in baseline + previous_seal if not (ROOT / r['path']).is_file() or sha(ROOT / r['path']) != r['sha256']]
    if changed:
        raise ValueError('Previously accepted evidence differs: ' + str(changed))
    joined = read_json(HERE / 'blind_review_analysis/blind_review_joined20.json')
    rows = joined['rows']
    assert len(rows) == len({r['case_id'] for r in rows}) == 20
    assert sha(HERE / 'ratings.csv') == joined['ratings']['sha256']
    with (HERE / 'ratings.csv').open(newline='', encoding='utf-8-sig') as stream:
        raw = {r['case_id']: r for r in csv.DictReader(stream)}
    for row in rows:
        original = raw[row['case_id']]
        assert row['meaning_preservation'] == original['meaning_preservation']
        assert row['fluency_1_to_5'] == int(original['fluency_1_to_5'])
        assert row['notes'] == original['notes']
    test_log = (HERE / 'project_tests.log').read_text()
    if not re.search(r'423 passed', test_log) or ' failed' in test_log:
        raise ValueError('Current full project tests must pass before packaging')
    meaning = joined['descriptive_by_meaning']
    brief = {**provenance('batch4_received_human_review_summary'), 'actual_corpus_size': 20,
             'human_ratings_source': ref(HERE / 'ratings.csv'),
             'counts': {k: proportion(g['n'], 20) for k, g in meaning.items()},
             'fluency_median': statistics.median(r['fluency_1_to_5'] for r in rows),
             'fluency_mean': statistics.mean(r['fluency_1_to_5'] for r in rows),
             'join': ref(HERE / 'blind_review_analysis/blind_review_joined20.json'),
             'preservation_verification': {'original_files_checked': len(baseline), 'batch4_sealed_artifacts_checked': len(previous_seal), 'changed': changed},
             'model_forwards': 0, 'threshold_changes': False,
             'limitations': 'User-supplied20-case ratings. Rater identity, independence and multiple raters not assumed. Descriptive audit, no population fidelity estimate, no posthoc sample filtering.'}
    if not (HERE / 'human_review_summary.json').exists():
        atomic_json(HERE / 'human_review_summary.json', brief)
    lines = ['# 本轮审阅入口 · Batch 4 + 人工盲审回填', '',
             '本包是本地审阅材料，不是公开发布包或含模型权重的一键推理环境。没有进行新模型推理、阈值重标定或事后样本筛选。旧注册、旧结果与定稿图保持原样。', '',
             '## 先读哪些文件', '',
             '1. 本文的新回填结论。',
             '2. `results/v3_expansion/batch4/batch4_results_summary.md` — 已验收的全量测试报告。',
             '3. `results/v3_expansion/batch4/figures/` — 4 张关键对比图，PNG 与 PDF。',
             '4. 本目录的 `blind_review_analysis/blind_review_joined20.csv` / `.json` — 逐例原始人工意见、自动三轴质量、4 检测器 × 3 阈值的 clean/v2b 分数与双向翻转。', '',
             '旧 Batch4 摘要与验收记录中的“人工盲审尚未收到”是当时的历史状态，未修改。本回填摘要及 receipt.json 是新增记录，应与旧报告一起阅读。包内原盲审模板仍为空白；本目录 ratings.csv 才是本次收到的完整原始评分，按字节保留。', '',
             '## 人工评分回填', '', '| 保义类别 | 篇数 | 比例（Wilson 95% CI） | 流畅度中位数 | MiniLM 余弦中位数 |', '|---|---:|---|---:|---:|']
    names = {'preserved': '保义', 'minor_drift': '轻微偏移', 'major_drift': '明显偏移'}
    for key in ('preserved', 'minor_drift', 'major_drift'):
        g, value = meaning[key], brief['counts'][key]
        lo, hi = value['wilson95']
        lines.append(f"| {names[key]} | {g['n']}/20 | {value['estimate']:.1%} [{lo:.1%}, {hi:.1%}] | {g['median_fluency']:g} | {g['quality_medians']['semantic_cosine']:.4f} |")
    lines += ['', f"20 篇总体流畅度中位数 {brief['fluency_median']:g}/5，均值 {brief['fluency_mean']:.2f}/5。较高语义余弦和流畅度不能替代人工保义判断。上述区间仅描述这20例计数的不确定性，不构成对360篇或其他作者总体的保义保证。", '',
              '## 保义分组内的检测翻转', '',
              '以下使用既有 cal_fpr05，不修改任何阈值。1→0 表示改写后不再指控，0→1 表示改写后新增指控。类别是人工质量分组，不是新筛选的基准测试集。', '',
              '| 人工类别 | n | Fast 1→0 / 0→1 | HC3 1→0 / 0→1 | RADAR 1→0 / 0→1 | Desklib 1→0 / 0→1 |', '|---|---:|---|---|---|---|']
    for key in ('preserved', 'minor_drift', 'major_drift'):
        g = meaning[key]
        cells = [f"{g['flips'][d + ':cal_fpr05']['1->0']} / {g['flips'][d + ':cal_fpr05']['0->1']}" for d in ('fast', 'hc3', 'radar', 'desklib')]
        lines.append('| ' + names[key] + f" | {g['n']} | " + ' | '.join(cells) + ' |')
    lines += ['', '20例的完整三阈值 2×2 计数及质量中位数见合表 JSON；不对小组作显著性、因果或普遍鲁棒性推断。不会因13例存在不同程度偏移而删除或重算原360篇的结果，也不能把检测下降一概称作严格保义规避。', '',
              '## 包含与省略', '',
              '- 包含 Batch4 全矩阵、配对统计、4,800 条逐条分数及完整分块、1,200 篇冻结输入、阈值/注册、历史重合复算证据、4张图、评分分析代码与必要数据。',
              '- 包含本次完整人工 ratings.csv、20例匿名对照及映射、720组自动三轴审计、20例合表和回填摘要。映射已揭盲，仅供完成评分后的审阅。',
              '- 不包含模型权重、环境依赖副本、字体缓存、机器日志、重复逐条 checkpoint/attempt 文件。全量分数归档保留了全部评分及 details.chunks，未删改输出。',
              '- 保留原工程相对目录便于定位。注册与旧哈希清单还引用省略的大模型/历史工程文件，不表示这些外部文件也在 ZIP 内。本包的实际完整性以根目录 PACKAGE_MANIFEST.json 为准。',
              '- 本包不是匿名公开数据发布。无任何外部上传、远端 CI 或 push。', '',
              '## 完整性与验证', '',
              f"本轮打包前重新检查 {len(baseline):,} 个原保护文件及 {len(previous_seal):,} 个 Batch4 已封存产物，未发现变动。项目测试本次再次运行 423 passed。ZIP 内每个文件的 SHA-256 与大小见 PACKAGE_MANIFEST.json；打包后逐项核验并检查 ZIP CRC。", '']
    (HERE / 'README_review.md').write_text('\n'.join(lines), encoding='utf-8')
    files = set()
    def add(path):
        if path.is_file():
            files.add(path)
    for p in AREA.iterdir():
        if p.is_file() and p.suffix in ('.json', '.jsonl', '.md', '.csv'):
            add(p)
    for folder in (AREA / 'figures', AREA / 'scripts', OUT / 'scripts', OUT / 'blind_review20'):
        for p in folder.rglob('*'):
            if '__pycache__' not in p.parts and p.suffix in ('.py', '.png', '.pdf', '.csv', '.json', '.md'):
                add(p)
    for p in (OUT / 'registrations').glob('v3_batch[34]*.json'):
        add(p)
    for name in ('rewrites_quality_v3.jsonl', 'batch3/blind_review_mapping20.json', 'corpora/test_ai_originals360_v2_manifest.json'):
        add(OUT / name)
    for name in ('test_scores4800.jsonl', 'scores_integrity.json', 'history_gate_passed.json'):
        add(EXEC / name)
    for p in EXEC.glob('*_receipt.json'):
        add(p)
    for p in (EXEC / 'verification').iterdir():
        if p.suffix in ('.json', '.py'):
            add(p)
    for p in (AREA / 'verification').glob('*.json'):
        add(p)
    for archive in read_json(AREA / 'legacy_overlap_plan.json')['legacy_archives']:
        # The old summaries embed author-machine absolute paths. Preserve them
        # in place, but omit them from this review ZIP, not silently redact them.
        for field in ('score_archive',):
            add(ROOT / archive[field]['path'])
    for p in (ROOT / 'humanizer_bench').rglob('*.py'):
        add(p)
    add(ROOT / 'scripts/analyze_essay.py')
    for p in HERE.rglob('*'):
        if p.suffix in ('.md', '.csv', '.json', '.py'):
            add(p)
    private = re.compile(rb'/Users/[A-Za-z0-9_.-]+|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:hf_[A-Za-z0-9]{24,}|sk-[A-Za-z0-9_-]{24,})\b|\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
    findings = []
    entries = []
    for p in sorted(files):
        if p.suffix in ('.json', '.jsonl', '.csv', '.md', '.py') and private.search(p.read_bytes()):
            findings.append(p.relative_to(ROOT).as_posix())
        entries.append({**ref(p), 'bytes': p.stat().st_size})
    # Public upstream source/model cards may contain public author email. Never
    # silently strip content: a finding stops publication of the bundle.
    if findings:
        atomic_json(HERE / 'packaging_scan_findings.json', {'status': 'needs_review', 'files': findings})
        raise ValueError('Review packaging privacy findings before ZIP creation')
    manifest = {**provenance('batch4_review_zip_payload_manifest'), 'files': entries,
                'file_count': len(entries), 'human_ratings_n': 20, 'detector_scores': 4800,
                'archive_scope': 'Local review only, no model weights or environment. Entries use project-relative paths.',
                'manifest_self_hash': 'Omitted to avoid recursive hash', 'privacy_scan': 'passed'}
    atomic_json(HERE / 'PACKAGE_MANIFEST.json', manifest)
    destination = HERE / 'humanizer_bench_batch4_review.zip'
    prefix = 'humanizer_bench_batch4_review/'
    with ZipFile(destination, 'x', compression=ZIP_DEFLATED, compresslevel=6) as z:
        for item in entries:
            z.write(ROOT / item['path'], prefix + item['path'])
        z.write(HERE / 'PACKAGE_MANIFEST.json', prefix + 'PACKAGE_MANIFEST.json')
        z.write(HERE / 'README_review.md', prefix + 'README_review.md')
    with ZipFile(destination) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist())) == len(entries) + 2
        for item in entries:
            data = z.read(prefix + item['path'])
            assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']
            assert sha(ROOT / item['path']) == item['sha256']
    atomic_json(HERE / 'package_verification.json', {**provenance('review_zip_acceptance'),
                'status': 'passed', 'archive': ref(destination), 'bytes': destination.stat().st_size,
                'payload_files': len(entries), 'zip_crc_passed': True, 'every_payload_sha256_checked': True,
                'source_files_unchanged_during_packaging': True, 'prior_evidence_changes': changed,
                'project_tests': '423 passed', 'privacy_scan': 'passed', 'no_new_inference': True})
    print(destination, destination.stat().st_size, 'bytes;', len(entries), 'payload files; all hashes and CRC passed.')


if __name__ == '__main__':
    main()
