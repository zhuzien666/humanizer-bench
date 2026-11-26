"""Post-run test receipts and a final local review handoff; no inference."""
import csv
import io
from pathlib import Path
import re
import sys
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, provenance, read_json, jsonl, ref, sha
from batch3_runtime import BATCH, ADDENDUM, atomic_json


def main():
    summary = read_json(BATCH / 'numerical_summary.json')
    latest_run = sorted((BATCH / 'runs').glob('*.json'))[-1]
    run = read_json(latest_run)
    assert run['status'] == 'completed_pending_maintainer_review'
    project_log = OUT / 'verification/batch3_project_tests_after.log'
    contracts_log = OUT / 'verification/batch3_all_contracts_after.log'
    project_text, contracts_text = project_log.read_text(), contracts_log.read_text()
    count = int(re.search(r'(\d+) passed', project_text).group(1))
    contract_count = int(re.search(r'Ran (\d+) tests', contracts_text).group(1))
    assert count >= 423 and contract_count >= 17 and '\nOK\n' in contracts_text
    assert 'FAILED' not in project_text and 'FAILED' not in contracts_text
    protected = read_json(OUT / 'verification/batch3_preexisting_files.json')['files']
    assert all(sha(ROOT / item['path']) == item['sha256'] for item in protected)
    cached_assets_checked = 0
    for spec in read_json(OUT / 'preflight/cached_generation_assets.json').values():
        snapshot = Path.home() / '.cache/huggingface/hub' / ('models--' + spec['model_id'].replace('/', '--')) / 'snapshots' / spec['revision']
        for item in spec['files']:
            assert sha(snapshot / item['filename']) == item['sha256']
            cached_assets_checked += 1
    assert summary['new_generation_counts'] == {'qwen': 90, 'mistral': 90, 'gemma': 120}
    assert summary['quality_pairs_n'] == 720 and summary['test_originals_n'] == 360
    with zipfile.ZipFile(OUT / 'blind_review20.zip') as archive:
        assert sorted(archive.namelist()) == ['ratings.csv', 'review_pairs.md']
        ratings = list(csv.DictReader(io.StringIO(archive.read('ratings.csv').decode())))
        assert len(ratings) == 20
        assert all(not value for row in ratings for key, value in row.items() if key != 'case_id')
    d = summary['quality_distributions']
    v2b = d['instruct_paraphrase_v2b']
    effective = v2b['effective_edit_rate']
    edits = [r['payload']['edit'] for r in jsonl(OUT / 'rewrites_quality_v3.jsonl')
             if r['identity']['condition'] == 'instruct_paraphrase_v2b']
    assert len(edits) == 360
    gate_breakdown = {'failed_effective_edit_n': sum(not e['effective_edit'] for e in edits),
                      'token_dissimilarity_below_015_n': sum(e['token_dissimilarity'] < .15 for e in edits),
                      'word_count_ratio_above_12_n': sum(e['word_count_ratio'] > 1.2 for e in edits),
                      'word_count_ratio_below_08_n': sum(e['word_count_ratio'] < .8 for e in edits),
                      'unchanged_n': sum(e['unchanged'] for e in edits),
                      'format_only_n': sum(e['format_only'] for e in edits)}
    lines = ['# Batch 3 完成摘要', '',
             '**Batch 3 已完成，停在人工审阅边界。未启动 Batch 4 检测或阈值标定。**', '',
             '## 生成与冻结', '',
             '- 新测试生成 **300/300**，Qwen90、Mistral90、Gemma120；复用原60篇，共360篇测试AI原文。开发集正式语料仅保留60真人，未扩跑开发集AI或旧Qwen指令改写。',
             '- 全部300篇完成后先冻结真实原文哈希，再执行360篇CPU sentence_merge和360篇v2b逐段改写；720组自动三轴审计均已完成。',
             f'- 300篇生成累计模型调用耗时 **{summary["generation_total_call_seconds"]/3600:.2f}小时**。本次完整协调运行经过 **{run["wall_clock_seconds"]/3600:.2f}小时**（含停止符验证、分阶段核验与归档，不含准备代码和最后软件测试）。',
             '- [360篇原文SHA256清单](corpora/test_ai_originals360_v2_manifest.json)；[授权补充注册](registrations/v3_batch3_registration_v2_addendum.json)。', '',
             '## v2b 有效编辑与三轴分布', '',
             f'有效编辑 **{effective["numerator"]}/{effective["denominator"]}（{effective["estimate"]*100:.1f}%）**，Wilson95%区间[{effective["wilson95"][0]*100:.1f}%, {effective["wilson95"][1]*100:.1f}%]。该工程指标要求差异度≥0.15、词数比[0.8,1.2]且非空改写/仅格式改写，不代表严格保义。', '',
             '下表为中位数[P25, P75]，完整最小值/最大值及计数见数值JSON。', '',
             '| 指标 | sentence_merge（360篇） | v2b（360篇） |',
             '|---|---:|---:|']
    for key, label in [('token_dissimilarity', '编辑差异度'), ('word_count_ratio', '词数比'),
                       ('semantic_cosine', 'MiniLM全文余弦'), ('delta_ppl', 'Pythia全文ΔPPL')]:
        cells = []
        for condition in ('sentence_merge', 'instruct_paraphrase_v2b'):
            q = d[condition][key]
            cells.append(f'{q["median"]:.4f} [{q["p25"]:.4f}, {q["p75"]:.4f}]')
        lines.append('| ' + label + ' | ' + ' | '.join(cells) + ' |')
    lines += ['',
              f'v2b逐段模型调用共{summary["v2b_paragraph_calls"]}次，累计调用耗时{summary["v2b_total_model_call_seconds"]/3600:.2f}小时；完全未变{v2b["unchanged_n"]}篇，仅格式改写{v2b["format_only_n"]}篇。全部输出原样保留，不因质量差而删除、清洗、修补或重跑。', '',
              f'门禁未通过{gate_breakdown["failed_effective_edit_n"]}篇。其中词数比高于1.2共{gate_breakdown["word_count_ratio_above_12_n"]}篇，低于0.8共{gate_breakdown["word_count_ratio_below_08_n"]}篇，差异度低于0.15共{gate_breakdown["token_dissimilarity_below_015_n"]}篇。这里的失败不能一概叫空改写。', '',
              'v2b按授权作为强编辑对照，不宣称严格保义。MiniLM余弦和Pythia ΔPPL只是描述性代理指标，不能替代独立人工判断。小试中已观察到的语义偏移限制继续保留。固定两题的文本级区间不代表题目或作者总体泛化。', '',
              '## Gemma 停止符', '',
              '开跑前单篇开发验证实际在token107自然停止，未触及长度上限。正式Gemma120篇均按冻结规则停止并仅在最终解码时移除控制标记，文本无字面量 `<end_of_turn>`。原始token序列、终止token及含控制符的原始解码全部保留在生成元数据中。该规则不用于事后清洗v2b文本。', '',
              '## 人工盲审包', '',
              '[下载20篇匿名盲审包](blind_review20.zip)。ZIP仅含 `review_pairs.md` 与未填写的 `ratings.csv`，隐藏模型、请求/种子、自动质量指标和检测分数。应只将该ZIP交给审阅者，不提供作者映射表或数值摘要。', '',
              '作者映射单独保存在 `batch3/blind_review_mapping20.json`，不在审阅目录或ZIP内。20个源请求来自预注册清单，未按编辑效果或模型分数挑选。人工评分尚未产生。', '',
              '## 验证', '',
              f'- 运行后项目测试 **{count} passed**，扩展性质检查 **{contract_count} passed**。测试使用技术样例，不是Batch4研究检测。',
              f'- 对既存{summary["preservation"]["preexisting_research_files_checked"]}个科研文件及原900清单中{summary["preservation"]["original900_non_metadata_files_checked"]}个非系统元数据文件核验，未发现变化；定稿图及旧注册保持不变。`.DS_Store`是系统目录视图元数据，排除且不回写。',
              '- 核验全部记录哈希、360篇原文哈希、原始/改写拼接、JSONL与检查点一致性、自然停止与无截断、720组审计全文token覆盖。全部新增公开JSON/JSONL/Markdown/CSV另作脱敏扫描；内部技术日志和第三方原始模型资产不属于对外审阅包。', '',
              '[机器可读完成凭据](batch3_completion_summary.json)；[完整数值分布](batch3/numerical_summary.json)。所有新增实验输出均在本目录，未启用远端CI、push或PR。']
    markdown = OUT / 'batch3_completion_summary.md'
    with markdown.open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')
    before = {f['path'] for f in read_json(OUT / 'verification/batch3_preexisting_files.json')['files']}
    artifact_files, warnings, scanned = [], [], 0
    for path in sorted(OUT.rglob('*')):
        if not path.is_file() or path.name == '.DS_Store' or path.suffix == '.lock' or '__pycache__' in path.parts or 'models' in path.relative_to(OUT).parts:
            continue
        if path.relative_to(ROOT).as_posix() in before:
            continue
        artifact_files.append(ref(path))
        if path.suffix in ('.json', '.jsonl', '.md', '.csv'):
            text = path.read_text(encoding='utf-8')
            if '/Users/' in text or '/private/' in text or 'Bearer ' in text or 'CLAUDE_CODE_OAUTH_TOKEN=' in text:
                warnings.append(path.relative_to(ROOT).as_posix())
            scanned += 1
    assert not warnings
    artifact_manifest = OUT / 'verification/batch3_artifact_manifest.json'
    atomic_json(artifact_manifest, {**provenance('batch3_final_new_artifact_hash_manifest'),
                'status': 'passed', 'files': artifact_files, 'public_evidence_files_scanned': scanned,
                'sanitization_warnings': warnings,
                'scope': 'New research artifacts/checkpoints/code and retained logs; mutable locks, OS metadata, bytecode and preexisting third-party model assets excluded. Only JSON/JSONL/MD/CSV scanned as public evidence.'})
    acceptance = {**provenance('batch3_completed_waiting_maintainer_review'),
                  'status': 'completed_pending_maintainer_review', 'execution_authorized': True, 'allow_batch4': False,
                  'registration': ref(ADDENDUM), 'numerical_results': ref(BATCH / 'numerical_summary.json'),
                  'completion_report': ref(markdown), 'artifact_manifest': ref(artifact_manifest),
                  'run_receipt': ref(latest_run), 'new_generation_completed_n': 300, 'test_ai_originals_n': 360,
                  'sentence_merge_n': 360, 'v2b_n': 360, 'quality_pairs_n': 720,
                  'v2b_effective_edit_rate': effective, 'blind_review_zip': ref(OUT / 'blind_review20.zip'),
                  'v2b_edit_gate_failure_breakdown': gate_breakdown,
                  'human_ratings': None, 'strict_fidelity_claim': False,
                  'post_run_tests': {'project_passed': count, 'expansion_property_passed': contract_count,
                                     'project_log': ref(project_log), 'expansion_log': ref(contracts_log)},
                  'post_test_protected_research_files_checked': len(protected),
                  'post_test_readonly_cached_generator_assets_checked': cached_assets_checked,
                  'integrity_and_sanitization': 'passed', 'batch4_started': False}
    atomic_json(OUT / 'batch3_completion_summary.json', acceptance)
    print('Completed Batch3 handoff; no Batch4. Effective edits',effective['numerator'],'/',effective['denominator'])


if __name__ == '__main__':
    main()
