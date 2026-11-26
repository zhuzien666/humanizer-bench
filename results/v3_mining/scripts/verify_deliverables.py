"""Independent recount and preservation checks for the new offline deliverables."""
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mining_common import OUT, ROOT, load_archive, provenance, ref, sha, sha_bytes, write_json


def png_info(path):
    content, offset, result = path.read_bytes(), 8, {}
    assert content[:8] == b'\x89PNG\r\n\x1a\n'
    while offset < len(content):
        n, kind = struct.unpack('>I4s', content[offset:offset + 8])
        payload = content[offset + 8:offset + 8 + n]
        if kind == b'IHDR':
            result['width'], result['height'] = struct.unpack('>II', payload[:8])
        if kind == b'pHYs':
            x, y, unit = struct.unpack('>IIB', payload)
            assert unit == 1
            result['dpi'] = [x * .0254, y * .0254]
        offset += n + 12
    assert all(abs(d - 300) < .01 for d in result['dpi'])
    return result


def main():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    data = load_archive()
    chunks = json.loads((OUT / 'chunk_aggregation_sensitivity.json').read_text())
    transitions = json.loads((OUT / 'transition_anatomy.json').read_text())
    confounders = json.loads((OUT / 'confounder_audit.json').read_text())
    profiles = json.loads((OUT / 'false_positive_humans_profile.json').read_text())
    checks = Counter()
    # Direct pairwise AUROC deliberately avoids the implementation's rank-sum.
    for c in chunks['cells']:
        rows = data['groups'][c['generator']][c['detector_index'], c['attack_index']]
        for strategy, metrics in c['strategies'].items():
            values = []
            for r in rows:
                saved = r['details']['chunks']
                if strategy == 'first_chunk_only':
                    value = saved[0]['score']
                elif strategy == 'max_chunk':
                    value = max(s['score'] for s in saved)
                elif strategy == 'min_chunk':
                    value = min(s['score'] for s in saved)
                else:
                    value = math.fsum((s['end'] - s['start']) * s['score'] for s in saved) / len(r['text'])
                    if value == .5 and any(s['score'] != .5 for s in saved):
                        value = math.nextafter(.5, 0.)
                values.append(value)
            humans = [v for v, r in zip(values, rows) if r['label'] == 0]
            ai = [v for v, r in zip(values, rows) if r['label'] == 1]
            auc = sum((a > h) + .5 * (a == h) for a in ai for h in humans) / (len(ai) * len(humans))
            assert abs(auc - metrics['auc']['estimate']) <= 1e-12
            assert metrics['fpr']['numerator'] == sum(v > .5 for v in humans)
            assert metrics['recall']['numerator'] == sum(v > .5 for v in ai)
            assert metrics['abstention_rate']['numerator'] == sum(v == .5 for v in values)
            assert metrics['accuracy']['numerator'] == sum((v > .5) == bool(r['label']) for v, r in zip(values, rows))
            checks['independent_strategy_cell_recounts'] += 1
    for c in transitions['cells']:
        before = data['groups'][c['generator']][c['detector_index'], None]
        after = data['groups'][c['generator']][c['detector_index'], c['attack_index']]
        for name, group in c['matrix'].items():
            expected = [{'row_id': a['row_id'], 'source': a['source']} for a, b in zip(before, after) if a['label'] == 1 and
                        ('TP' if a['score'] > .5 else 'FN') + '->' + ('TP' if b['score'] > .5 else 'FN') == name]
            assert expected == [{k: r[k] for k in ('row_id', 'source')} for r in group['cases']]
            assert len(expected) == group['rate_of_all_ai']['numerator']
            checks['transition_categories_recounted'] += 1
    for case in transitions['cases']:
        name = case.get('generator', 'qwen')
        for detector, profile in case['score_profiles'].items():
            d = 0 if detector.startswith('fast_') else 1
            for role, payload in (profile.items() if 'before' in profile else [('human', profile)]):
                if role not in ('before', 'after', 'human'):
                    continue
                attack = case['attack_index'] if role == 'after' else None
                r = data['groups'][name][d, attack][case['row_id']]
                assert payload['text_sha256'] == r['text_sha256']
                assert payload['saved_weighted_score'] == r['score']
                for exported, original in zip(payload['chunks'], r['details']['chunks']):
                    assert all(exported[k] == original[k] for k in ('start', 'end', 'tokens', 'score'))
                    assert exported['text_sha256'] == sha_bytes(original['text'].encode())
                assert len(payload['chunks']) == len(r['details']['chunks'])
                checks['case_score_profiles_exact'] += 1
    assert Counter(r['group'] for r in confounders['records']) == {'Human': 30, 'Qwen': 30, 'Mistral': 30}
    expected_fp = {r['source'] for r in data['groups']['qwen'][0, None] if not r['label'] and r['score'] > .5}
    assert expected_fp == {r['source'] for r in profiles['profiles']}
    checks['surface_records'] = len(confounders['records'])
    figure_manifest = json.loads((OUT / 'figure_manifest.json').read_text())
    figure_checks = {}
    for name, figure in figure_manifest['figures'].items():
        for item in figure['inputs'] + figure['outputs']:
            assert sha(ROOT / item['path']) == item['sha256'], item['path']
        png = next(ROOT / p['path'] for p in figure['outputs'] if p['path'].endswith('.png'))
        pdf = png.with_suffix('.pdf')
        pdfimages = subprocess.check_output(['pdfimages', '-list', str(pdf)], text=True)
        assert len(pdfimages.strip().splitlines()) == 2, 'Unexpected raster image in vector PDF'
        figure_checks[name] = {'png': png_info(png), 'pdf_embedded_raster_images': 0}
    old = json.loads((OUT / 'verification/preexisting_files.json').read_text())
    changed = [p for p, digest in old['files'].items() if not (ROOT / p).is_file() or sha(ROOT / p) != digest]
    assert not changed, 'Preexisting file modified'
    report = {'status': 'passed', 'checks': dict(checks), 'figures': figure_checks,
              'preexisting_files_checked': len(old['files']), 'preexisting_files_changed': changed,
              'weighted_score_max_abs_error': max(r['max_score_abs_error'] for r in chunks['weighted_validation']),
              'weighted_metric_max_abs_error': max(v for r in chunks['weighted_validation'] for v in r['metric_abs_errors'].values()),
              'weighted_prediction_agreement': {'numerator': sum(r['prediction_agreement']['numerator'] for r in chunks['weighted_validation']),
                                                'denominator': sum(r['prediction_agreement']['denominator'] for r in chunks['weighted_validation'])},
              'provenance': provenance(data, 'independent_mining_deliverable_verification', started, clock)}
    write_json(OUT / 'verification/deliverable_checks.json', report)
    print('Independent verification passed;', len(old['files']), 'preexisting files unchanged')


if __name__ == '__main__':
    main()
