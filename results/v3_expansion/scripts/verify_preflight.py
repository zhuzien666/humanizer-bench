"""Independent archive/hash/coverage checks, without any new model inference."""
from collections import Counter
from datetime import datetime
import math
from pathlib import Path
import subprocess
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, sha, sha_bytes, write_json
from pilot_quality import edit_metrics
sys.path.insert(0, str(ROOT))
from scripts.analyze_essay import wilson_interval


def rate(numerator, denominator):
    return {'numerator': numerator, 'denominator': denominator, 'estimate': numerator / denominator,
            'wilson_95': wilson_interval(numerator, denominator)}


def main():
    clock = time.perf_counter()
    registrations = [read_json(OUT / 'registrations' / name) for name in ('pilot3_registration.json', 'v3_batch3_registration.json', 'pilot_quality_api_amendment.json')]
    bound = {f['path']: f['sha256'] for registration in registrations for f in registration['frozen_files']}
    for path, digest in bound.items():
        assert sha(ROOT / path) == digest, 'Frozen binding differs: ' + path
    assert registrations[1]['execution_authorized'] is False
    assert not list((OUT / 'generations').glob('*')) if (OUT / 'generations').exists() else True
    before = read_json(OUT / 'verification/preexisting_files.json')
    changed = [p for p, digest in before['files'].items() if not (ROOT / p).is_file() or sha(ROOT / p) != digest]
    assert set(changed) == set(before['only_authorized_existing_file_updates'])
    old900 = read_json(ROOT / 'results/v3_mining/verification/preexisting_files.json')['files']
    assert all(sha(ROOT / p) == digest for p, digest in old900.items())
    cohorts = read_json(OUT / 'preflight/corpus_manifest.json')['cohorts']
    for task, cohort in cohorts.items():
        rows = jsonl(ROOT / cohort['path'])
        assert len(rows) == 60 and len({r['source'] for r in rows}) == 60
        for row in rows:
            assert row['task_id'] == task and row['label'] == 0
            assert sha_bytes(row['text'].encode()) == row['text_sha256']
        for index, saved in enumerate(cohort['retained_samples']):
            assert sha_bytes(canonical(rows[index])) == saved['record_canonical_sha256']
    requests = jsonl(OUT / 'corpora/prospective_generation_requests.jsonl')
    assert len(requests) == 480 and len({r['request_id'] for r in requests}) == 480
    counts = Counter((r['request']['task']['task_id'], r['generator_key']) for r in requests)
    assert sum(counts.values()) == 480
    for row in requests:
        assert sha_bytes(canonical(row['request'])) == row['request_id']
    run = read_json(OUT / 'pilot/rewrite_run.json')
    assert run['status'] == 'completed' and run['actual_corpus_size'] == 3
    assert datetime.fromisoformat(registrations[0]['utc_timestamp']) < datetime.fromisoformat(run['utc_timestamp'])
    assert datetime.fromisoformat(registrations[1]['utc_timestamp']) < datetime.fromisoformat(run['utc_timestamp'])
    rewritten = jsonl(OUT / 'pilot/rewrites3.jsonl')
    quality = jsonl(OUT / 'pilot/quality3_compat.jsonl')
    assert len(rewritten) == len(quality) == 3
    config = read_json(OUT / 'models/strong_rewriter/config.json')
    eos = config['eos_token_id']
    eos = [eos] if isinstance(eos, int) else eos
    for row, audited in zip(rewritten, quality):
        assert row['status'] == 'completed'
        assert sha_bytes(canonical(row['request'])) == row['request_sha256']
        assert row['request']['input']['task_id'] == 'asap2:23337'
        assert row['request']['input']['split'] == 'development'
        output, details = row['output'], row['output']['details']
        assert output['text'] == details['raw_text']
        assert sha_bytes(output['text'].encode()) == row['text_sha256'] == audited['text_sha256']
        assert sha_bytes(canonical(output)) == row['output_sha256']
        assert details['finish_reason'] == 'stop' and details['generated_token_ids'][-1] in eos
        assert len(details['generated_token_ids']) < 2048
        assert edit_metrics(row['request']['input']['text'], output['text']) == audited['edit']
        for role in ('before', 'after'):
            encoding = audited['semantic'][role]
            assert encoding['covered_content_tokens'] == encoding['content_token_count']
            assert all(c['model_tokens_including_special'] <= 256 for c in encoding['chunks'])
            likelihood = audited['fluency'][role]
            targets = [i for w in likelihood['windows'] for i in range(w['target_start'], w['end_token'])]
            assert targets == list(range(1, likelihood['input_tokens']))
            assert likelihood['scored_tokens'] == len(targets)
            nll = math.fsum(w['mean_nll'] * w['scored_tokens'] for w in likelihood['windows']) / len(targets)
            assert abs(nll - likelihood['mean_nll']) <= 1e-12
    quality_summary = read_json(OUT / 'pilot/quality_summary_compat.json')
    assert quality_summary['status'] == 'completed' and quality_summary['native_special_token_fixture'] == 'exact match'
    effective = sum(r['edit']['effective_edit'] for r in quality)
    rates = {'technical_completion': rate(len(rewritten), 3), 'effective_edit': rate(effective, 3),
             'format_only': rate(sum(r['edit']['format_only'] for r in quality), 3),
             'unchanged': rate(sum(r['edit']['unchanged'] for r in quality), 3)}
    figure_manifest = read_json(OUT / 'figure_revision/figure_manifest.json')
    for item in figure_manifest['figures'].values():
        for file in item['inputs'] + item['outputs'] + item['previous_outputs']:
            assert sha(ROOT / file['path']) == file['sha256']
        pdf = next(ROOT / f['path'] for f in item['outputs'] if f['path'].endswith('.pdf'))
        listing = subprocess.check_output(['pdfimages', '-list', str(pdf)], text=True)
        assert len(listing.strip().splitlines()) == 2
    report = {**provenance('independent_preflight_preservation_and_coverage_verification'), 'status': 'passed',
              'frozen_bindings_checked': len(bound), 'preexisting_files_fingerprinted': len(before['files']),
              'only_changed_preexisting_files': changed, 'original_accepted_files_unchanged': len(old900),
              'human_cohorts': {k: v['n'] for k, v in cohorts.items()}, 'future_generation_requests': len(requests),
              'request_counts': [{'task_id': k[0], 'generator': k[1], 'n': v} for k, v in sorted(counts.items())],
              'actual_new_rewrites': len(rewritten), 'actual_new_test_generations': 0,
              'actual_new_study_detector_scores': 0, 'pilot_rates': rates,
              'engineering_gate_passed': effective == 3,
              'ready_for_full_batch3': False,
              'readiness_reason': 'Maintainer confirmation required; effective-edit pilot gate additionally fails.' if effective < 3 else 'Maintainer confirmation required.',
              'previous_audit_failure_preserved': ref(OUT / 'pilot/quality_summary.json'),
              'guard_scope': 'Pilot generation and quality workers report0 Python socket attempts and use offline pinned local model assets. Not a complete OS-level traffic audit.',
              'wall_clock_seconds': time.perf_counter() - clock}
    write_json(OUT / 'verification/preflight_checks.json', report)
    print('Verified original', len(old900), 'files unchanged; only six authorized figure updates;', effective, '/3 effective edits')


if __name__ == '__main__':
    main()
