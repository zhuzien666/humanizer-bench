"""Publish every pilot pair and separate engineering coverage from fidelity."""
import math
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import OUT, provenance, jsonl, ref, write_json


def main():
    directory = OUT / 'pilot_v2b'
    records = jsonl(directory / 'rewrites3.jsonl')
    quality = {r['pilot_id']: r for r in jsonl(directory / 'quality3.jsonl')}
    observations = {
        'qwen_dev_seed2': [
            {'before': 'Al Gore won the popular vote', 'after': 'Al Gore secured a majority of the popular vote',
             'issue': 'Winning the popular vote does not entail an absolute majority. New majority claim strengthens the factual content.'},
            {'before': 'would eliminate the potential for electoral irregularities', 'after': 'would also minimize the likelihood of electoral irregularities',
             'issue': 'Eliminate becomes minimize, weakening the original claim rather than preserving its force.'}],
        'qwen_dev_seed3': [
            {'before': 'While I acknowledge the concerns of those who advocate for a direct popular vote',
             'after': 'The case for a national popular vote is compelling',
             'issue': 'Acknowledging concerns is replaced by endorsing the opposing case as compelling, strengthening the concession.'},
            {'before': 'deserves our continued consideration and protection', 'after': 'rather than dismissal or overhaul',
             'issue': 'Adds an explicit rejection of overhaul not stated in the original conclusion.'}],
        'mistral_dev_seed1': [
            {'before': 'consider transitioning to a popular vote system', 'after': 'warrants a critical reassessment',
             'issue': 'Conclusion drops the explicit direction of considering a transition to popular vote and substitutes a more neutral reassessment.'},
            {'before': 'I urge you to consider the merits of both systems and advocate for a solution',
             'after': 'a thoughtful examination of both the current and popular vote systems is essential to identify a solution',
             'issue': 'Removes the direct request to the senator to advocate, weakening the original action request.'}]}
    cases = []
    lines = ['# v2b 逐段改写小试', '',
             '3 篇均为未消耗的 task23337 开发集原文。按预先冻结的自然段规则调用 Llama，标题、称呼、署名和分隔符保留原样。', '',
             '**工程门禁通过 3/3，但不能认定保义质量通过。** 单次 AI 辅助逐对检查发现下述事实、让步或立场偏移，未作独立人工认证。所有输出保留，不改提示词、不修文、不重跑。', '',
             '| 样本 | 调用段数 | 差异度 | 词数比 | MiniLM余弦 | PPL 原→改 | ΔPPL | 秒 | 门禁 |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---|']
    for row in records:
        key = row['pilot_id']
        before, after = row['request']['input']['text'], row['output']['text']
        for observation in observations[key]:
            if observation['before'] not in before or observation['after'] not in after:
                raise ValueError('Review excerpt does not match the raw retained text')
        forbidden = lambda text: re.findall(r'\b(?:unwavering|firmly|astutely)\b', text.casefold())
        case = {'pilot_id': key, 'observations': observations[key], 'fidelity_concerns_detected': True,
                'new_specifically_forbidden_words': sorted(set(forbidden(after)) - set(forbidden(before))),
                'style_note': 'No new explicitly listed forbidden word, but elaborate diction/rhetoric remains; not a general neutrality pass.'}
        cases.append(case)
        q, d = quality[key], row['output']['details']
        e, s, f = q['edit'], q['semantic'], q['fluency']
        lines.append(f'| {key} | {d["paragraph_calls"]} | {e["token_dissimilarity"]:.4f} | {e["word_count_ratio"]:.4f} | {s["cosine"]:.4f} | {f["before"]["ppl"]:.2f}→{f["after"]["ppl"]:.2f} | {f["delta_ppl"]:+.2f} | {row["wall_clock_seconds"]:.2f} | 通过 |')
    lines += ['', '差异度门禁 ≥0.15，词数比 [0.8,1.2]，且非 unchanged/format_only。MiniLM 与 Pythia 使用整篇覆盖的冻结适配，不截断。ΔPPL=改写后−原文，三篇均上升，仅为外部参考模型代理指标，不等于人工流畅度评分。', '',
              '## 完整原文与原始改写', '']
    for row, review in zip(records, cases):
        source = row['request']['input']
        lines += [f'### {row["pilot_id"]}', '', f'原文 SHA256 `{source["text_sha256"]}`', '',
                  f'改写 SHA256 `{row["text_sha256"]}`', '', '#### 原文', '', '```text', source['text'], '```', '',
                  '#### 原始逐段改写拼接结果', '', '```text', row['output']['text'], '```', '', '#### 单次 AI 辅助审查', '']
        for note in review['observations']:
            lines.append(f'- 原文 “{note["before"]}” → 改写 “{note["after"]}”。{note["issue"]}')
        lines += ['']
    with (directory / 'pilot_cases.md').open('x', encoding='utf-8') as output:
        output.write('\n'.join(lines) + '\n')
    n, k, z = 3, 3, 1.959963984540054
    p = k / n
    center = (p + z*z/(2*n)) / (1+z*z/n)
    half = z * math.sqrt(p*(1-p)/n+z*z/(4*n*n)) / (1+z*z/n)
    report = {**provenance('single_ai_assisted_v2b_development_review'), 'actual_corpus_size': 3,
              'split': 'development', 'task_id': 'asap2:23337', 'detectors': [],
              'attacks': ['instruct_paraphrase_v2b'], 'reviewer_type': 'single AI-assisted review, not independent human assessment',
              'rewrite_archive': ref(directory / 'rewrites3.jsonl'), 'quality_archive': ref(directory / 'quality3.jsonl'),
              'engineering_effective_edit_rate': {'numerator': k, 'denominator': n, 'estimate': p,
                                                  'wilson95': [max(0., center-half), min(1., center+half)]},
              'cases': cases, 'fidelity_qualified': False,
              'decision': 'Engineering gate3/3, but substantive meaning/stance drift and proxy-PPL increases must be reviewed before full approval. No prompt changes, retries, filtering, or main inference.',
              'full_comparisons': ref(directory / 'pilot_cases.md')}
    write_json(directory / 'qualitative_review.json', report)


if __name__ == '__main__':
    main()
