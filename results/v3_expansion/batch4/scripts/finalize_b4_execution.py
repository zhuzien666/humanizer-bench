"""Final immutable acceptance: input/score hashes, preservation, tests, sanitization."""
from collections import Counter
import re
from b4x_common import *
from b4x_scoring import export
from b4x_gate import finalize_gate


def main():
    verify_authorization()
    export()
    finalize_gate()
    baseline = read_json(EXEC / 'verification/preexisting_files.json')
    changed = [f['path'] for f in baseline['files'] if not (ROOT / f['path']).is_file() or sha(ROOT / f['path']) != f['sha256']]
    if changed:
        raise ValueError('Preexisting research/source file changed: ' + str(changed))
    cached = read_json(AREA / 'legacy_cached_assets.json')
    from pathlib import Path
    for model in cached.values():
        directory = Path.home() / '.cache/huggingface/hub' / ('models--' + model['model_id'].replace('/', '--')) / 'snapshots' / model['revision']
        for item in model['files']:
            if sha(directory / item['filename']) != item['sha256']:
                raise ValueError('Legacy cached model/tokenizer changed')
    tests = read_json(EXEC / 'verification/test_results.json')
    if any(r['return_code'] != 0 for r in tests['runs']) or tests['project_passed'] < 423:
        raise ValueError('Required tests failed or regressed below423')
    old = {r['path'] for r in baseline['files']}
    files = [p for p in AREA.rglob('*') if p.is_file() and p.relative_to(ROOT).as_posix() not in old
             and not any(x in p.parts for x in ('__pycache__', 'plot_cache', 'plot_dependencies'))
             and p.name not in ('.DS_Store', 'worker.lock', 'status.json') and p.suffix not in ('.log', '.pyc')]
    files.append(AUTH)
    # Raw third-party assets are preexisting and excluded by the snapshot.
    # Scan exported evidence, not regex source literals or active local logs.
    patterns = {'local_home_path': re.compile(r'/Users/[A-Za-z0-9_.-]+'),
                'private_key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
                'access_token': re.compile(r'\b(?:hf_[A-Za-z0-9]{24,}|sk-[A-Za-z0-9_-]{24,})\b'),
                'bearer_token': re.compile(r'Bearer\s+[A-Za-z0-9._-]{20,}', re.I),
                'email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')}
    findings, scanned = [], 0
    for path in files:
        if path.suffix not in ('.json', '.jsonl', '.md', '.csv', '.txt'):
            continue
        scanned += 1
        content = path.read_text(encoding='utf-8')
        for name, pattern in patterns.items():
            if pattern.search(content):
                findings.append({'file': path.relative_to(ROOT).as_posix(), 'category': name})
    scan = {**provenance('batch4_new_evidence_sanitization'), 'status': 'passed' if not findings else 'needs_review',
            'scanned_text_artifacts': scanned, 'findings': findings,
            'scope': 'New JSON/JSONL/MD/CSV/TXT evidence only. Excludes source-regex literals, cache, preexisting models and active logs. No essay cleaning or posthoc text alteration.'}
    atomic_json(EXEC / 'verification/sanitization.json', scan)
    if findings:
        raise ValueError('Sanitization finding requires review, not silent text cleaning')
    files.append(EXEC / 'verification/sanitization.json')
    manifest = {**provenance('batch4_execution_artifact_hash_seal'),
                'files': [ref(p) for p in sorted(set(files))],
                'exclusions': 'Active log files, worker/status, plot cache and bytecode; this seal and completion avoid self-reference.'}
    atomic_json(EXEC / 'verification/artifact_manifest.json', manifest)
    sources = jsonl(AREA / 'test1200_manifest.jsonl')
    counts = Counter((r['task_id'], r['condition']) for r in sources)
    atomic_json(EXEC / 'verification/completion.json', {
        **provenance('batch4_full_execution_acceptance'), 'status': 'passed_waiting_user_review',
        'execution_authorization': ref(AUTH), 'base_registration_unchanged': ref(BASE),
        'actual_test_documents': len(sources), 'detector_scores': 4800,
        'test_counts': [{'task_id': k[0], 'condition': k[1], 'n': v} for k, v in sorted(counts.items())],
        'protected_preexisting_files_checked': len(baseline['files']), 'changed_preexisting_files': changed,
        'new_artifacts_sealed': len(manifest['files']), 'artifact_manifest': ref(EXEC / 'verification/artifact_manifest.json'),
        'tests': tests, 'sanitization': ref(EXEC / 'verification/sanitization.json'),
        'all_scores_chunks_decisions_and_neutral_fractions_verified': True,
        'historical_overlap': ref(EXEC / 'history_gate_passed.json'),
        'blind_review': '20-case anonymous package retained; human ratings not yet supplied. Join CLI provided and blank form rejected.',
        'report': ref(AREA / 'batch4_results_summary.md'), 'remote_ci': False, 'push': False})
    print('Batch4 acceptance PASSED; preserved', len(baseline['files']), 'preexisting files;', len(manifest['files']), 'new sealed artifacts.', flush=True)


if __name__ == '__main__':
    main()
