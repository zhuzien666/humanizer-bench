"""Recount frozen archives for the five manuscript questions; no model inference."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/latex_revision/20261125_v5'
AREA = ROOT / 'results/v3_expansion/batch4'
sys.path.insert(0, str(ROOT / 'results/v3_mining/scripts'))
from mining_common import load_archive, GUARD


def ref(path):
    return {'path': str(path.relative_to(ROOT)),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def summarize(rows, heldout):
    counts = defaultdict(Counter)
    neutral_examples = []
    for row in rows:
        key = row['identity']['detector_key']
        payload = row['payload'] if heldout else row
        score, details = payload['score'], payload['details']
        c = counts[key]
        c['document_scores'] += 1
        c['exact_0.5_documents'] += score == .5
        c['documents_rounding_to_0.5_at_6_decimals'] += round(score, 6) == .5
        c['aggregate_cancellation_ties'] += details['raw_aggregate_score'] == .5 and score != .5
        if heldout:
            assert payload['abstained'] == (score == .5)
        for chunk in details['chunks']:
            c['chunks'] += 1
            c['exact_0.5_chunks'] += chunk['score'] == .5
            if chunk['score'] == .5:
                native = chunk['detector_details'] or {}
                neutral_examples.append({'detector': key, 'sample_id': row['identity']['sample_id'],
                                         'condition': row['identity'].get('condition'),
                                         'span': [chunk['start'], chunk['end']], 'tokens': chunk['tokens'],
                                         'abstention_reason': native.get('abstention_reason'),
                                         'blank_input': native.get('blank_input'),
                                         'score': chunk['score']})
    return {'by_detector': dict(counts), 'neutral_chunk_cases': neutral_examples,
            'total_document_scores': sum(c['document_scores'] for c in counts.values()),
            'total_exact_0.5_documents': sum(c['exact_0.5_documents'] for c in counts.values()),
            'total_chunks': sum(c['chunks'] for c in counts.values()),
            'total_exact_0.5_chunks': sum(c['exact_0.5_chunks'] for c in counts.values())}


def main():
    started = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    test_path = AREA / 'execution/test_scores4800.jsonl'
    dev_path = AREA / 'development_scores240.jsonl'
    frozen_path = AREA / 'frozen_thresholds.json'
    frozen = json.loads(frozen_path.read_text())
    test, dev = read_lines(test_path), read_lines(dev_path)
    assert len(test) == 4800 and len(dev) == 240
    assert len({(r['identity']['detector_key'], r['identity']['sample_id']) for r in test}) == 4800
    old = load_archive()
    panels, threshold_checks = [], {}
    old_artist_path = ROOT / 'results/figure_redesign/20261123_selected_v2/old_fig4_scores_and_thresholds.json'
    old_artist = json.loads(old_artist_path.read_text())
    for key, specification in frozen['detectors'].items():
        values = sorted(r['score'] for r in dev if r['identity']['detector_key'] == key)
        points = specification['points']
        assert points['cal_fpr_strict']['threshold'] == values[-1]
        assert points['cal_fpr05']['threshold'] == values[56]
        threshold_checks[key] = {name: {'threshold': v['threshold'],
            'dev_exceedances': sum(s != .5 and s > v['threshold'] for s in values)}
            for name, v in points.items()}
    for d, key in enumerate(['fast', 'hc3']):
        for generator in ['qwen', 'mistral']:
            rows = old['groups'][generator][d, None]
            points = [{k: r[k] for k in ['source', 'label', 'score', 'text_sha256']} for r in rows]
            for label, origin in [(0, 'human'), (1, 'ai')]:
                actual = [r['score'] for r in rows if r['label'] == label]
                archived = next(r['scores'] for r in old_artist['scores'] if
                    (r['detector'], r['generator'], r['origin']) == (key, generator, origin))
                assert actual == archived
            strict = frozen['detectors'][key]['points']['cal_fpr_strict']['threshold']
            human = [r for r in points if r['label'] == 0]
            panels.append({'detector': key, 'generator': generator, 'cohort': 'Car-Free Cities historical held-out 30',
                           'threshold_fitting_cohort': 'Electoral College development 60',
                           'points': points, 'strict_threshold': strict,
                           'heldout_human_exceedances': [r for r in human if r['score'] != .5 and r['score'] > strict]})
    report = {
        'kind': 'archive_only_manuscript_clarification_audit_no_new_inference',
        'utc_timestamp': datetime.now(timezone.utc).isoformat(),
        'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'dataset': frozen['dataset'], 'split': 'development and held-out test; separate historical nested view',
        'seed': frozen['seed'], 'threshold': threshold_checks,
        'detectors': {k: v['detector'] for k, v in frozen['detectors'].items()},
        'attacks': ['human unchanged', 'clean', 'sentence_merge', 'instruct_paraphrase_v2b'],
        'library_versions_of_scoring': frozen['library_versions'],
        'actual_corpus_size': {'heldout_unique_inputs': 1200, 'heldout_detector_scores': len(test),
                               'development_humans': 60, 'development_detector_scores': len(dev)},
        'source_files': [ref(p) for p in [test_path, dev_path, frozen_path, old_artist_path]],
        'heldout': summarize(test, True), 'development': summarize(dev, False),
        'figure_A1': panels,
        'float_equality': {'comparison': 'exact == 0.5; no tolerance or decimal rounding',
                           'previous_binary64': math.nextafter(.5, 0.),
                           'next_binary64': math.nextafter(.5, 1.)},
        'guard': GUARD, 'wall_clock_seconds': time.perf_counter() - started}
    assert report['heldout']['total_exact_0.5_documents'] == 0
    assert report['development']['total_exact_0.5_documents'] == 0
    (OUT / 'archive-audit.json').write_text(json.dumps(report, indent=2) + '\n')
    for name in ['heldout', 'development']:
        print(name, {k: report[name][k] for k in ['total_document_scores', 'total_exact_0.5_documents',
                                                 'total_chunks', 'total_exact_0.5_chunks']})
        print(report[name]['by_detector'])
    print('A1 human exceedances:', [(p['detector'], p['generator'],
                                    len(p['heldout_human_exceedances'])) for p in panels])


if __name__ == '__main__':
    main()
