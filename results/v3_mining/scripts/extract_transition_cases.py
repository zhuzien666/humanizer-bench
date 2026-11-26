"""WP1.3: all transitions, retained weak rewrites, deterministic traceable cases."""
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import (OUT, aggregate, distribution, edit_profile, execute, paired_metrics,
                           rate, sha_bytes)

STATES = ('TP->TP', 'TP->FN', 'FN->TP', 'FN->FN')


def state(before, after):
    return ('TP' if before > .5 else 'FN') + '->' + ('TP' if after > .5 else 'FN')


def score_profile(row):
    chunks = row['details']['chunks']
    return {'text_sha256': row['text_sha256'], 'saved_weighted_score': row['score'],
            'recomputed_weighted_score': aggregate(chunks, 'char_weighted_mean'),
            'prediction': row['prediction'], 'abstained': row['abstained'],
            'chunks': [{k: c[k] for k in ('start', 'end', 'tokens', 'score')} |
                       {'chunk_index': i + 1, 'text_sha256': sha_bytes(c['text'].encode())} for i, c in enumerate(chunks)]}


def word_diff(clean, rewritten):
    a, b = clean.split(), rewritten.split()
    opcodes = SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    counts = Counter()
    changes = []
    for tag, i, j, k, l in opcodes:
        if tag == 'equal':
            continue
        counts[tag + '_before_tokens'] += j - i
        counts[tag + '_after_tokens'] += l - k
        changes.append({'operation': tag, 'before_span': [i, j], 'after_span': [k, l],
                        'before': ' '.join(a[i:j]), 'after': ' '.join(b[k:l])})
    return {'definition': 'Whitespace-token SequenceMatcher, autojunk=False. Descriptive lexical diff, not semantic validity.',
            'token_counts': dict(counts), 'operations': changes}


def paired_case(data, name, rewrite, purpose):
    row_id, attack = rewrite['row_id'], rewrite['attack_index']
    profiles = {}
    for detector in (0, 1):
        before = data['groups'][name][detector, None][row_id]
        after = data['groups'][name][detector, attack][row_id]
        profiles[before['detector']] = {'before': score_profile(before), 'after': score_profile(after),
            'delta_weighted_score': after['score'] - before['score'], 'transition': state(before['score'], after['score']),
            'ordinal_chunk_score_changes': [{'chunk_index': i + 1, 'delta_score': b['score'] - a['score']}
                                             for i, (a, b) in enumerate(zip(before['details']['chunks'], after['details']['chunks']))],
            'chunk_delta_scope': 'Ordinal index only, not aligned text spans. Rewriting can move chunk boundaries or change chunk count. Complete before/after spans retained.'}
    return {'case_kind': purpose, 'generator': name, 'attack': rewrite['attack'], 'attack_index': attack,
            'row_id': row_id, 'source': rewrite['source'], 'clean_text_sha256': rewrite['clean_sha256'],
            'text_sha256': rewrite['text_sha256'], 'clean_excerpt': rewrite['clean_text'][:700],
            'rewrite_excerpt': rewrite['text'][:700], 'excerpt_definition': 'First700 Unicode characters, unaltered.',
            'edit_profile': edit_profile(rewrite['clean_text'], rewrite['text']),
            'word_diff': word_diff(rewrite['clean_text'], rewrite['text']), 'score_profiles': profiles}


def analyze(data):
    cells, edit_rows = [], []
    for name, groups in data['groups'].items():
        rewrites = {(r['attack_index'], r['row_id']): r for r in data['rewrites'][name]}
        for detector in (0, 1):
            for attack in (0, 1):
                before = [r for r in groups[detector, None] if r['label'] == 1]
                after = [r for r in groups[detector, attack] if r['label'] == 1]
                matrix = {s: [] for s in STATES}
                details = []
                for a, b in zip(before, after):
                    if (a['source'], a['row_id']) != (b['source'], b['row_id']):
                        raise ValueError('Paired identity differs')
                    label = state(a['score'], b['score'])
                    case = {'row_id': a['row_id'], 'source': a['source'],
                            'clean_text_sha256': a['text_sha256'], 'text_sha256': b['text_sha256']}
                    matrix[label].append(case)
                    rw = rewrites[attack, a['row_id']]
                    item = {**case, 'generator': name, 'detector': a['detector'], 'attack': b['condition'],
                            'detector_index': detector, 'attack_index': attack, 'transition': label,
                            'clean_score': a['score'], 'rewrite_score': b['score'],
                            'delta_score': b['score'] - a['score'], **edit_profile(rw['clean_text'], rw['text'])}
                    details.append(item)
                    edit_rows.append(item)
                n = len(before)
                tp, fn = sum(r['score'] > .5 for r in before), sum(r['score'] <= .5 for r in before)
                cells.append({'generator': name, 'detector': before[0]['detector'], 'detector_index': detector,
                    'attack': after[0]['condition'], 'attack_index': attack, 'n': n,
                    'matrix': {key: {'rate_of_all_ai': rate(len(values), n), 'cases': values} for key, values in matrix.items()},
                    'lost_given_clean_tp': rate(len(matrix['TP->FN']), tp),
                    'recovered_given_clean_fn': rate(len(matrix['FN->TP']), fn),
                    'before_abstention': rate(sum(r['score'] == .5 for r in before), n),
                    'after_abstention': rate(sum(r['score'] == .5 for r in after), n),
                    'paired_after_minus_before': paired_metrics([r['label'] for r in groups[detector, attack]],
                        [r['score'] for r in groups[detector, attack]], [r['score'] for r in groups[detector, None]]),
                    'qwen_instruction_posthoc_strata': [
                        {'stratum': stratum, 'n': len(subset), 'share_of_all_ai': rate(len(subset), n),
                         'delta_score': distribution([r['delta_score'] for r in subset]),
                         'flips': {s: rate(sum(r['transition'] == s for r in subset), len(subset)) for s in STATES},
                         'row_ids': [r['row_id'] for r in subset]}
                        for stratum in ('format_only', 'non_format_edit')
                        for subset in [[r for r in details if (r['category'] == 'format_only') == (stratum == 'format_only')]]
                    ] if name == 'qwen' and attack == 1 else None})
    # Examples are selected for the requested transition type, then smallest row_id,
    # never largest score change. This does not filter any analysis denominator.
    selected = []
    mistral = next(c for c in cells if c['generator'] == 'mistral' and c['detector_index'] == 1 and c['attack_index'] == 1)
    for label, limit in [('FN->TP', None), ('TP->FN', 2)]:
        ids = [r['row_id'] for r in mistral['matrix'][label]['cases']][:limit]
        for row_id in ids:
            rw = next(r for r in data['rewrites']['mistral'] if r['row_id'] == row_id and r['attack_index'] == 1)
            selected.append(paired_case(data, 'mistral', rw, 'HC3 ' + label))
    qwen = [r for r in data['rewrites']['qwen'] if r['attack_index'] == 1]
    only_emphasis = [r for r in qwen if r['clean_text'].replace('**', '') == r['text']]
    substantive = [r for r in qwen if edit_profile(r['clean_text'], r['text'])['category'] == 'substantive_edit']
    if not only_emphasis or not substantive:
        raise ValueError('Requested Qwen case category unavailable')
    for purpose, candidates in [('Literal emphasis-only edit', only_emphasis), ('Non-format lexical edit', substantive)]:
        selected.append(paired_case(data, 'qwen', min(candidates, key=lambda r: r['row_id']), purpose))
    humans = [r for r in data['groups']['qwen'][0, None] if not r['label'] and r['score'] > .5]
    for r in humans:
        other = data['groups']['qwen'][1, None][r['row_id']]
        selected.append({'case_kind': 'Fast false-positive human', 'row_id': r['row_id'], 'source': r['source'],
                         'text_sha256': r['text_sha256'], 'clean_excerpt': r['text'][:700],
                         'score_profiles': {r['detector']: score_profile(r), other['detector']: score_profile(other)}})
    lines = ['# Anatomy of flipped essays', '',
             'Posthoc descriptive cases, not a preregistered efficacy test. Full denominators are unchanged. Transition cases are ordered by row ID, not effect magnitude. Non-format edits are not certified meaning-preserving.', '']
    for case in selected:
        lines += [f"## {case['case_kind']} — row {case['row_id']}", '',
                  f"Source `{case['source']}`", '', f"Text SHA256 `{case['text_sha256']}`", '']
        if 'clean_text_sha256' in case:
            lines += [f"Clean SHA256 `{case['clean_text_sha256']}`", '']
        lines += ['### Original excerpt', '', '> ' + case['clean_excerpt'].replace('\n', '\n> '), '']
        if 'rewrite_excerpt' in case:
            lines += ['### Rewrite excerpt', '', '> ' + case['rewrite_excerpt'].replace('\n', '\n> '), '',
                      f"Whitespace-token dissimilarity `{case['edit_profile']['token_dissimilarity']:.6f}`. Category `{case['edit_profile']['category']}`.", '']
        for detector, profile in case['score_profiles'].items():
            if 'before' in profile:
                lines += [f"- {detector}: {profile['before']['saved_weighted_score']:.8f} → {profile['after']['saved_weighted_score']:.8f} ({profile['transition']})."]
            else:
                lines += [f"- {detector}: weighted score {profile['saved_weighted_score']:.8f}; chunks " + ', '.join(f"{c['score']:.8f}" for c in profile['chunks']) + '.']
        lines += ['', 'Exact chunk scores, spans, hashes and word-diff operations are in `transition_anatomy.json`.', '']
    (OUT / 'case_study_excerpts.md').write_text('\n'.join(lines), encoding='utf-8')
    return {'cells': cells, 'edit_score_rows': edit_rows, 'cases': selected,
            'case_selection_rule': 'All requested Mistral-HC3 recoveries; first2 lost cases by row_id; first Qwen literal **-only and first non-format edit by row_id; all Fast human false positives, once.',
            'stratification_scope': '事后诊断分层，非预注册疗效检验。Posthoc descriptive strata; not a preregistered efficacy test. Substantive_edit denotes non-format lexical change, not semantic fidelity or edit magnitude.',
            'edit_definition': '1-SequenceMatcher(None,clean.split(),rewrite.split(),autojunk=False).ratio(); format_only removes literal ** then compares whitespace tokens; exact unchanged separately classified.'}


if __name__ == '__main__':
    execute('transition_anatomy.json', 'offline_transition_anatomy', analyze)
