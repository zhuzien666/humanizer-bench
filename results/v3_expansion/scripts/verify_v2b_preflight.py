"""Independent archive recount, frozen hashes, full coverage and preservation."""
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, sha, sha_bytes, write_json
from pilot_quality import edit_metrics
from v2b_protocol import paragraph_parts, paragraph_seed


def main():
    baseline = read_json(OUT / 'verification/v2b_preexisting_files.json')
    changed = [f['path'] for f in baseline['files'] if not (ROOT / f['path']).is_file() or sha(ROOT / f['path']) != f['sha256']]
    os_metadata_changes = [p for p in changed if Path(p).name == '.DS_Store']
    research_changes = [p for p in changed if p not in os_metadata_changes]
    if research_changes:
        raise ValueError('Preexisting research evidence changed: ' + str(research_changes))
    original900 = read_json(ROOT / 'results/v3_mining/verification/preexisting_files.json')['files']
    original_changed = [p for p, digest in original900.items() if sha(ROOT / p) != digest]
    assert all(Path(p).name == '.DS_Store' for p in original_changed)
    registrations = ['pilot_v2b_registration.json', 'gemma_smoke_registration.json',
                     'gemma_smoke_transport_amendment.json', 'v3_batch3_registration_v2.json']
    bindings_checked = 0
    for name in registrations:
        for item in read_json(OUT / 'registrations' / name)['frozen_files']:
            if sha(ROOT / item['path']) != item['sha256']:
                raise ValueError('Registered binding differs: ' + item['path'])
            bindings_checked += 1
    cached_assets_checked = 0
    for spec in read_json(OUT / 'preflight/cached_generation_assets.json').values():
        snapshot = Path.home() / '.cache/huggingface/hub' / ('models--' + spec['model_id'].replace('/', '--')) / 'snapshots' / spec['revision']
        for item in spec['files']:
            path = snapshot / item['filename']
            assert path.stat().st_size == item['bytes'] and sha(path) == item['sha256']
            cached_assets_checked += 1
    inputs = jsonl(OUT / 'pilot_v2b/inputs3.jsonl')
    old = jsonl(OUT / 'pilot/inputs3.jsonl')
    assert {r['source_request_id'] for r in old}.isdisjoint(r['source_request_id'] for r in inputs)
    calls = jsonl(OUT / 'pilot_v2b/paragraph_calls.jsonl')
    rewrites = jsonl(OUT / 'pilot_v2b/rewrites3.jsonl')
    qualities = {r['pilot_id']: r for r in jsonl(OUT / 'pilot_v2b/quality3.jsonl')}
    assert len(inputs) == len(rewrites) == len(qualities) == 3
    for source, row in zip(inputs, rewrites):
        assert source['task_id'] == 'asap2:23337' and source['split'] == 'development'
        assert source['text_sha256'] == sha_bytes(source['text'].encode())
        relevant = {c['part_index']: c for c in calls if c['pilot_id'] == source['pilot_id']}
        pieces = []
        for part in paragraph_parts(source['text']):
            if part['action'] == 'preserve':
                pieces.append(part['text'])
                continue
            call = relevant[part['part_index']]
            assert call['status'] == 'completed'
            assert call['request']['paragraph'] == part['text']
            assert call['request']['seed'] == paragraph_seed(source['source_request_id'], part['part_index'])
            assert call['request_sha256'] == sha_bytes(canonical(call['request']))
            assert call['output_sha256'] == sha_bytes(canonical(call['output']))
            details = call['output']['details']
            assert details['finish_reason'] == 'stop' and details['generated_token_ids'][-1] in (128001, 128008, 128009)
            assert len(details['generated_token_ids']) < 1024 and details['input_tokens'] <= 4096
            pieces.append(call['output']['text'])
        assert ''.join(pieces) == row['output']['text']
        assert sha_bytes(canonical(row['output'])) == row['output_sha256']
        assert sha_bytes(row['output']['text'].encode()) == row['text_sha256']
        q = qualities[row['pilot_id']]
        assert q['edit'] == edit_metrics(source['text'], row['output']['text'])
        assert q['input_text_sha256'] == source['text_sha256'] and q['text_sha256'] == row['text_sha256']
        for side in ('before', 'after'):
            semantic, fluency = q['semantic'][side], q['fluency'][side]
            assert semantic['covered_content_tokens'] == semantic['content_token_count']
            ranges = [(c['begin_content_token'], c['end_content_token']) for c in semantic['chunks']]
            assert ranges[0][0] == 0 and ranges[-1][1] == semantic['content_token_count']
            assert all(a[1] == b[0] for a, b in zip(ranges, ranges[1:]))
            targets = [i for w in fluency['windows'] for i in range(w['target_start'], w['end_token'])]
            assert targets == list(range(1, fluency['input_tokens']))
    assert len(calls) == 20
    requests = jsonl(OUT / 'corpora/prospective_test_requests_v2.jsonl')
    assert len(requests) == 300
    assert Counter(r['generator_key'] for r in requests) == {'qwen': 90, 'mistral': 90, 'gemma': 120}
    assert all(r['request']['task']['task_id'] != 'asap2:23337' for r in requests)
    assert all(r['request_id'] == sha_bytes(canonical(r['request'])) for r in requests)
    historic = jsonl(OUT / 'corpora/historical_ai_reuse60.jsonl')
    assert len(historic) == 60
    for generator in ('qwen', 'mistral'):
        archive = {r['request_id']: r for r in jsonl(ROOT / f'results/asap2-text_{generator}_generation-main-v1.generations.jsonl')}
        for item in (r for r in historic if r['generator_key'] == generator):
            original = archive[item['request_id']]
            assert original['status'] == 'completed' and original['request']['seed'] == item['seed']
            assert original['output_sha256'] == item['output_sha256'] == sha_bytes(canonical(original['output']))
            assert item['text_sha256'] == sha_bytes(original['output']['text'].encode())
    smoke = read_json(OUT / 'gemma_smoke/generation.json')
    assert smoke['status'] == 'completed' and smoke['request']['task']['task_id'] == 'asap2:23337'
    assert smoke['request']['seed'] == 8000
    assert smoke['output_sha256'] == sha_bytes(canonical(smoke['output']))
    assert smoke['output']['details']['finish_reason'] == 'stop'
    draft = read_json(OUT / 'registrations/v3_batch3_registration_v2.json')
    assert draft['execution_authorized'] is False and draft['new_generation_requests_n'] == 300
    assert draft['strong_rewrites_planned_n'] == 360 and draft['test_ai_originals_n'] == 360
    assert set(draft['conditions']) == {'clean', 'sentence_merge', 'instruct_paraphrase_v2b'}
    selection = read_json(OUT / 'corpora/blind_review_selection20_v2.json')
    population = {r['request_id'] for r in requests + historic}
    assert len(population) == 360 and len(selection['cases']) == 20
    assert all(r['request_id'] in population for r in selection['cases'])
    assert not any((OUT / p).exists() for p in ('generations', 'rewrites_quality_v3.jsonl'))
    warnings = []
    new_paths = []
    old_paths = {f['path'] for f in baseline['files']}
    for path in OUT.rglob('*'):
        if not path.is_file() or path.relative_to(ROOT).as_posix() in old_paths:
            continue
        if 'models' in path.relative_to(OUT).parts or path.suffix not in ('.json', '.jsonl', '.md'):
            continue
        text = path.read_text(encoding='utf-8')
        if '/Users/' in text or '/private/' in text or 'Bearer ' in text or 'CLAUDE_CODE_OAUTH_TOKEN=' in text:
            warnings.append(path.relative_to(ROOT).as_posix())
        new_paths.append(path.relative_to(ROOT).as_posix())
    assert not warnings
    report = {**provenance('independent_v2b_preflight_verification'), 'status': 'passed',
              'preexisting_files_checked': len(baseline['files']), 'preexisting_research_files_changed': research_changes,
              'changed_paths_including_os_metadata': changed, 'os_metadata_changes': os_metadata_changes,
              'os_metadata_policy': 'Only exact .DS_Store names are OS directory-view metadata, not research evidence. Concurrent changes were observed, not reverted or attributed to a verified process. Original strict-verifier failure retained in v2b_checks.log. No blanket claim that all900 raw filesystem entries are byte-identical.',
              'original900_files_fingerprinted': len(original900), 'original900_identical': len(original900)-len(original_changed),
              'original900_changed_os_metadata': original_changed,
              'all_original_accepted_research_files_and_approved_figures_unchanged': True,
              'frozen_bindings_checked': bindings_checked, 'development_rewrites_completed': 3,
              'read_only_cached_generator_assets_checked': cached_assets_checked,
              'paragraph_calls_completed': len(calls), 'complete_raw_reconstruction': True,
              'semantic_and_causal_token_coverage': 'all content tokens and every causal target after first, exactly once',
              'gemma_development_smoke_completed': 1, 'new_main_generations': 0, 'new_main_rewrites': 0,
              'study_detector_inference': 'Not invoked; only existing project technical tests and registered quality models run.',
              'planned_new_test_requests': len(requests), 'planned_reused_originals': len(historic),
              'new_public_evidence_files_scanned': len(new_paths), 'sanitization_warnings': warnings,
              'sanitization_scope': 'New JSON/JSONL/Markdown evidence only, excludes raw third-party model assets and internal technical logs.',
              'project_suite_log': ref(OUT / 'verification/v2b_project_suite.log'),
              'property_tests_log': ref(OUT / 'verification/v2b_all_property_tests.log'),
              'execution_authorized': False}
    write_json(OUT / 'verification/v2b_preflight_checks.json', report)
    print('Passed research-evidence checks;',len(baseline['files']),'files checked;',len(os_metadata_changes),
          'OS .DS_Store changes disclosed;',bindings_checked,'frozen bindings;3 essays/20 calls/1 smoke only.')


if __name__ == '__main__':
    main()
