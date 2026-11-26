"""Archive-only completeness checks, anonymous human review, measured summary."""
from collections import Counter
import csv
import io
import math
from pathlib import Path
import random
import re
import sys
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, canonical, jsonl, provenance, read_json, ref, sha, sha_bytes
from batch3_runtime import ADDENDUM, BATCH, atomic_json, load_checkpoint, status, verify_authorization, stage_lock
from batch3_text import frozen_originals, generation_identity, rewrite_identity
from pilot_quality import edit_metrics
from v2b_protocol import paragraph_parts, paragraph_seed


def quantiles(values):
    ordered = sorted(values)
    def at(fraction):
        position = fraction * (len(ordered) - 1)
        low = math.floor(position)
        high = math.ceil(position)
        return ordered[low] + (ordered[high] - ordered[low]) * (position - low)
    return {'n': len(ordered), 'min': ordered[0], 'p25': at(.25), 'median': at(.5),
            'p75': at(.75), 'max': ordered[-1]}


def rate(k, n):
    z, estimate = 1.959963984540054, k / n
    center = (estimate + z*z/(2*n)) / (1+z*z/n)
    half = z*math.sqrt(estimate*(1-estimate)/n+z*z/(4*n*n)) / (1+z*z/n)
    return {'numerator': k, 'denominator': n, 'estimate': estimate,
            'wilson95': [max(0., center-half), min(1., center+half)]}


def check_output(payload, cap):
    output = payload['output']
    details = output['details']
    assert sha_bytes(canonical(output)) == payload['output_sha256']
    assert sha_bytes(output['text'].encode()) == payload['text_sha256']
    assert details['finish_reason'] == 'stop' and 0 < len(details['generated_token_ids']) < cap
    assert output['text'].strip()


def check_coverage(payload):
    for side in ('before', 'after'):
        sem, flu = payload['semantic'][side], payload['fluency'][side]
        intervals = [(c['begin_content_token'], c['end_content_token']) for c in sem['chunks']]
        assert intervals[0][0] == 0 and intervals[-1][1] == sem['content_token_count']
        assert all(a[1] == b[0] for a, b in zip(intervals, intervals[1:]))
        assert sem['covered_content_tokens'] == sem['content_token_count']
        targets = [i for w in flu['windows'] for i in range(w['target_start'], w['end_token'])]
        assert targets == list(range(1, flu['input_tokens']))
        assert len(targets) == flu['scored_tokens']
        weighted = math.fsum(w['mean_nll'] * w['scored_tokens'] for w in flu['windows']) / len(targets)
        assert math.isclose(weighted, flu['mean_nll'], rel_tol=1e-12)
        assert math.isclose(math.exp(weighted), flu['ppl'], rel_tol=1e-12)
    assert payload['fluency']['delta_ppl'] == payload['fluency']['after']['ppl'] - payload['fluency']['before']['ppl']
    assert -1 <= payload['semantic']['cosine'] <= 1


def blind_package(originals):
    selection = read_json(OUT / 'corpora/blind_review_selection20_v2.json')
    by_id = {r['source_request_id']: r for r in originals}
    chosen = list(selection['cases'])
    random.Random(731905).shuffle(chosen)
    pairs = ['# Anonymous paired-text review', '',
             'Read each original and rewrite. In the separate rating sheet, rate meaning as preserved, minor_drift, or major_drift, and fluency from1 (poor) to5 (natural). Leave factual and wording observations in notes. No model, automated-quality, or detector information is supplied.', '']
    mapping, rating_rows = [], []
    for index, selected in enumerate(chosen, 1):
        source = by_id[selected['request_id']]
        case_id = f'case_{index:03d}'
        rewrite = load_checkpoint(OUT / 'rewrites/v2b' / (source['source_request_id'] + '.json'))['payload']
        pairs += [f'## {case_id}', '', '### Original', '', '```text', source['text'], '```', '',
                  '### Rewrite', '', '```text', rewrite['text'], '```', '']
        rating_rows.append([case_id, '', '', ''])
        mapping.append({'case_id': case_id, 'source_request_id': source['source_request_id'],
                        'generator_key': source['generator_key'], 'task_id': source['task_id'],
                        'original_text_sha256': source['text_sha256'], 'rewrite_text_sha256': rewrite['text_sha256'],
                        'condition': 'instruct_paraphrase_v2b'})
    csv_buffer = io.StringIO(newline='')
    writer = csv.writer(csv_buffer)
    writer.writerow(['case_id', 'meaning_preservation', 'fluency_1_to_5', 'notes'])
    writer.writerows(rating_rows)
    content = {'review_pairs.md': ('\n'.join(pairs) + '\n').encode(),
               'ratings.csv': csv_buffer.getvalue().encode()}
    package = OUT / 'blind_review20'
    package.mkdir(exist_ok=True)
    for filename, data in content.items():
        path = package / filename
        if path.exists():
            assert path.read_bytes() == data
        else:
            with path.open('xb') as stream:
                stream.write(data)
    zip_path = OUT / 'blind_review20.zip'
    if zip_path.exists():
        with zipfile.ZipFile(zip_path) as archive:
            assert sorted(archive.namelist()) == sorted(content)
            assert all(archive.read(name) == data for name, data in content.items())
    else:
        with zipfile.ZipFile(zip_path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in content.items():
                entry = zipfile.ZipInfo(name, date_time=(2026, 11, 22, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(entry, data)
    # Identity mapping never enters the reviewer directory or ZIP.
    mapping_path = BATCH / 'blind_review_mapping20.json'
    record = {'selection': ref(OUT / 'corpora/blind_review_selection20_v2.json'),
              'shuffle_seed': 731905, 'cases': mapping, 'human_ratings': None}
    if mapping_path.exists():
        assert read_json(mapping_path) == record
    else:
        atomic_json(mapping_path, record)
    review_text = content['review_pairs.md'].decode()
    for forbidden in ('mlx-community/', 'source_request_id', 'generation_seed', 'MiniLM', 'Pythia', 'AUROC', '/Users/'):
        assert forbidden not in review_text
    assert not re.search(r'\b(?:qwen|mistral|gemma|llama)\b', review_text, re.IGNORECASE)
    return {'n': 20, 'zip': ref(zip_path), 'reviewer_files': [ref(package / name) for name in content],
            'mapping_kept_outside_package': ref(mapping_path), 'human_ratings': None,
            'scope': 'Twenty fixed selected v2b original/rewrite pairs; exact body text, anonymous case IDs. No generator identity, automated quality metric or detector score metadata.'}


def main():
    verify_authorization()
    baseline = read_json(OUT / 'verification/batch3_preexisting_files.json')
    changed = [f['path'] for f in baseline['files'] if not (ROOT / f['path']).is_file() or sha(ROOT / f['path']) != f['sha256']]
    if changed:
        raise ValueError('Protected preexisting research file changed: ' + str(changed))
    original900 = read_json(ROOT / 'results/v3_mining/verification/preexisting_files.json')['files']
    original_research = {p: digest for p, digest in original900.items() if Path(p).name != '.DS_Store'}
    assert all(sha(ROOT / p) == digest for p, digest in original_research.items())
    draft = read_json(OUT / 'registrations/v3_batch3_registration_v2.json')
    originals = frozen_originals()
    original_manifest = read_json(OUT / 'corpora/test_ai_originals360_v2_manifest.json')
    counts = Counter((r['task_id'], r['generator_key']) for r in originals)
    assert len(counts) == 6 and all(n == 60 for n in counts.values())
    requests = jsonl(OUT / 'corpora/prospective_test_requests_v2.jsonl')
    assert len(requests) == 300
    generation_seconds, generation_counts, tokens, terminals = Counter(), Counter(), Counter(), Counter()
    original_by_id = {r['source_request_id']: r for r in originals}
    generation_records = []
    for item in requests:
        row = load_checkpoint(OUT / 'generations/checkpoints' / item['generator_key'] / (item['request_id'] + '.json'), generation_identity(item))
        check_output(row['payload'], item['request']['model']['max_new_tokens'])
        generation_records.append(row)
        original = original_by_id[item['request_id']]
        assert original['text'] == row['payload']['output']['text']
        assert original['text_sha256'] == row['payload']['text_sha256']
        assert sha_bytes(canonical(item['request'])) == item['request_id']
        details = row['payload']['output']['details']
        generation_seconds[item['generator_key']] += details['wall_clock_seconds']
        generation_counts[item['generator_key']] += 1
        tokens[item['generator_key']] += len(details['generated_token_ids'])
        terminals[str(details['generated_token_ids'][-1])] += 1
        if item['generator_key'] == 'gemma':
            assert '<end_of_turn>' not in row['payload']['output']['text']
            assert details['gemma_native_stop_and_decode']['stop_token_ids'] == [1, 107]
            assert details['generated_token_ids'][-1] in (1, 107)
    assert generation_counts == {'qwen': 90, 'mistral': 90, 'gemma': 120}
    assert jsonl(OUT / 'generations/new_test_generations300.jsonl') == generation_records
    from humanizer_bench.attacks.sentence_merge import SentenceMergeAttack
    quality_groups = {'sentence_merge': [], 'instruct_paraphrase_v2b': []}
    rewrite_records = {'sentence_merge': [], 'v2b': []}
    audit_records = []
    paragraph_calls, paragraph_seconds = 0, 0.
    for source in originals:
        source_id = source['source_request_id']
        for folder, condition in (('sentence_merge', 'sentence_merge'), ('v2b', 'instruct_paraphrase_v2b')):
            row = load_checkpoint(OUT / 'rewrites' / folder / (source_id + '.json'), rewrite_identity(source, condition))
            payload = row['payload']
            rewrite_records[folder].append(row)
            assert sha_bytes(payload['text'].encode()) == payload['text_sha256']
            if folder == 'sentence_merge':
                assert SentenceMergeAttack(rate=1.0, seed=0).transform(source['text']) == payload['text']
            else:
                pieces, call_refs = [], []
                parts = paragraph_parts(source['text'])
                for part in parts:
                    if part['action'] == 'preserve':
                        pieces.append(part['text'])
                        continue
                    call = load_checkpoint(OUT / 'rewrites/v2b_paragraphs' / source_id / f'{part["part_index"]:04d}.json')
                    check_output(call['payload'], 1024)
                    assert call['identity']['request']['paragraph'] == part['text']
                    assert call['identity']['request']['seed'] == paragraph_seed(source_id, part['part_index'])
                    assert call['identity']['request']['model'] == draft['conditions']['instruct_paraphrase_v2b']['model']
                    assert call['identity']['request']['rewrite_protocol'] == draft['conditions']['instruct_paraphrase_v2b']['protocol']
                    pieces.append(call['payload']['output']['text'])
                    call_refs.append(ref(OUT / 'rewrites/v2b_paragraphs' / source_id / f'{part["part_index"]:04d}.json'))
                    paragraph_calls += 1
                    paragraph_seconds += call['payload']['output']['details']['wall_clock_seconds']
                assert ''.join(pieces) == payload['text'] and payload['no_postprocessing'] is True
                assert payload['paragraph_checkpoints'] == call_refs
            audit = load_checkpoint(OUT / 'audit/checkpoints' / folder / (source_id + '.json'))
            assert audit['identity']['input_text_sha256'] == source['text_sha256']
            assert audit['identity']['text_sha256'] == payload['text_sha256']
            assert audit['identity']['models_and_methods'] == draft['quality']
            assert audit['payload']['edit'] == edit_metrics(source['text'], payload['text'])
            check_coverage(audit['payload'])
            quality_groups[condition].append(audit['payload'])
            audit_records.append(audit)
    audit_export = jsonl(OUT / 'rewrites_quality_v3.jsonl')
    assert len(audit_export) == 720 and audit_export == audit_records
    assert jsonl(OUT / 'rewrites/sentence_merge360.jsonl') == rewrite_records['sentence_merge']
    assert jsonl(OUT / 'rewrites/v2b360.jsonl') == rewrite_records['v2b']
    review = blind_package(originals)
    distributions = {}
    for condition, rows in quality_groups.items():
        distributions[condition] = {'n': len(rows),
            'effective_edit_rate': rate(sum(r['edit']['effective_edit'] for r in rows), len(rows)),
            'unchanged_n': sum(r['edit']['unchanged'] for r in rows),
            'format_only_n': sum(r['edit']['format_only'] for r in rows),
            'token_dissimilarity': quantiles([r['edit']['token_dissimilarity'] for r in rows]),
            'word_count_ratio': quantiles([r['edit']['word_count_ratio'] for r in rows]),
            'semantic_cosine': quantiles([r['semantic']['cosine'] for r in rows]),
            'delta_ppl': quantiles([r['fluency']['delta_ppl'] for r in rows]),
            'delta_nll': quantiles([r['fluency']['delta_nll'] for r in rows]),
            'positive_delta_ppl_rate': rate(sum(r['fluency']['delta_ppl'] > 0 for r in rows), len(rows))}
    # Scan public evidence, not the frozen third-party model blobs/internal logs.
    warnings, scanned = [], 0
    preexisting_paths = {f['path'] for f in baseline['files']}
    for path in OUT.rglob('*'):
        if not path.is_file() or 'models' in path.relative_to(OUT).parts or path.relative_to(ROOT).as_posix() in preexisting_paths:
            continue
        if path.suffix not in ('.json', '.jsonl', '.md', '.csv'):
            continue
        text = path.read_text(encoding='utf-8')
        if '/Users/' in text or '/private/' in text or 'Bearer ' in text or 'CLAUDE_CODE_OAUTH_TOKEN=' in text:
            warnings.append(path.relative_to(ROOT).as_posix())
        scanned += 1
    assert not warnings
    summary = {**provenance('batch3_corpus_rewrites_quality_complete'),
               'status': 'corpus_and_audits_complete_pending_post_run_tests', 'split': 'test',
               'registration': ref(ADDENDUM), 'actual_corpus_size': 360, 'detectors': [],
               'attacks': ['sentence_merge', 'instruct_paraphrase_v2b'],
               'new_generation_completion': rate(sum(generation_counts.values()), 300),
               'new_generation_counts': dict(generation_counts), 'generation_call_seconds': dict(generation_seconds),
               'generation_total_call_seconds': sum(generation_seconds.values()),
               'generation_output_tokens': dict(tokens), 'generation_terminal_token_counts': dict(terminals),
               'historical_originals_reused_n': 60, 'test_originals_n': 360,
               'originals_manifest': ref(OUT / 'corpora/test_ai_originals360_v2_manifest.json'),
               'sentence_merge_completed_n': 360, 'v2b_completed_n': 360,
               'v2b_paragraph_calls': paragraph_calls, 'v2b_total_model_call_seconds': paragraph_seconds,
               'quality_pairs_n': 720, 'quality_distributions': distributions,
               'human_blind_review': review, 'human_ratings': None,
               'preservation': {'preexisting_research_files_checked': len(baseline['files']),
                                'original900_non_metadata_files_checked': len(original_research),
                                'changed_research_files': changed, 'os_metadata_excluded': '.DS_Store only; no restoration'},
               'sanitization': {'public_files_scanned': scanned, 'warnings': warnings,
                                'scope': 'All new JSON/JSONL/Markdown/CSV evidence, including author checkpoints/registrations/corpora and reviewer package; third-party assets and internal technical logs excluded.'},
               'limitations': ['v2b is accepted as a strong-edit control, NOT strictly meaning-preserving. No output cleanup, filtering or quality-driven reruns.',
                               'MiniLM cosine/Pythia PPL are descriptive proxies. Independent human review remains unmeasured.',
                               'Two fixed test tasks and no Batch4 detector inference or calibration in this batch.'],
               'batch4_started': False}
    target = BATCH / 'numerical_summary.json'
    if target.exists():
        old = read_json(target)
        for key in ('new_generation_counts', 'quality_distributions', 'originals_manifest'):
            assert old[key] == summary[key]
    else:
        atomic_json(target, summary)
    status('corpus_audits_verified', 720, 720, blind_review_pairs=20, batch4_started=False)


if __name__ == '__main__':
    with stage_lock():
        main()
