"""Save measured budgets and a new approval-gated, test-only Batch3 draft."""
from collections import Counter
from pathlib import Path
import statistics
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, provenance, read_json, jsonl, ref, write_json


def main():
    pilot = read_json(OUT / 'registrations/pilot_v2b_registration.json')
    quality_summary = read_json(OUT / 'pilot_v2b/quality_summary.json')
    smoke = read_json(OUT / 'gemma_smoke/smoke_summary.json')
    rewrites = jsonl(OUT / 'pilot_v2b/rewrites3.jsonl')
    quality = jsonl(OUT / 'pilot_v2b/quality3.jsonl')
    if any(r['status'] != 'completed' for r in (quality_summary, smoke)):
        raise ValueError('Do not replace measurement with an assumed success')
    old = read_json(OUT / 'registrations/v3_batch3_registration.json')
    requests = jsonl(OUT / 'corpora/prospective_test_requests_v2.jsonl')
    historical = jsonl(OUT / 'corpora/historical_ai_reuse60.jsonl')
    counts = Counter(r['generator_key'] for r in requests)
    sources = [ROOT / 'results' / name for name in (
        'asap2-text_qwen_generation-main_20261120-002730-484448.json',
        'asap2-text_mistral_generation-main_20261120-005132-250726.json')]
    measured = read_json(OUT / 'preflight/time_estimates.json')['measured']['historical_generation_seconds_per_essay']
    generation = {g: counts[g] * per for g, per in {**measured, 'gemma': smoke['single_essay_seconds']}.items()}
    essay_times = [r['wall_clock_seconds'] for r in rewrites]
    mean_rewrite = statistics.mean(essay_times)
    mean_quality = statistics.mean(r['wall_clock_seconds'] for r in quality)
    point = {'generation300': sum(generation.values()), 'paragraph_rewrite360': 360 * mean_rewrite,
             'quality720_pairs': 720 * mean_quality + 10, 'merge360_and_archival_allowance': 300}
    nondecode_estimate = max(0., smoke['single_essay_seconds'] - smoke['generated_tokens'] / smoke['generation_tps'])
    gemma_near_cap_estimate = nondecode_estimate + (smoke['model']['max_new_tokens'] - 1) / smoke['generation_tps']
    low = .8 * point['generation300'] + .8 * point['paragraph_rewrite360'] + .5 * point['quality720_pairs'] + 300
    generation_high = max(1.6 * point['generation300'],
                          1.6 * (generation['qwen'] + generation['mistral']) + counts['gemma'] * gemma_near_cap_estimate)
    high = generation_high + 1.8 * point['paragraph_rewrite360'] + 3 * point['quality720_pairs'] + 900
    budget = {**provenance('streamlined_batch3_measured_time_budget_v2'), 'status': 'estimated_not_executed',
              'actual_corpus_size': 3, 'detectors': [], 'attacks': ['sentence_merge', 'instruct_paraphrase_v2b'],
              'device': ref(OUT / 'preflight/device.json'), 'models': old['models'],
              'rewrite_model': pilot['model'], 'quality_models': pilot['quality'],
              'current_measurement_counts': {'development_rewrite_essays': 3, 'gemma_development_smoke': 1},
              'measured': {'historical_generation_seconds_per_essay': measured,
                           'gemma_smoke_seconds': smoke['single_essay_seconds'], 'gemma_generation_tps': smoke['generation_tps'],
                           'gemma_peak_mlx_memory_gb': smoke['peak_mlx_memory_gb'],
                           'gemma_smoke_generated_tokens': smoke['generated_tokens'],
                           'paragraph_rewrite_essay_seconds': essay_times, 'paragraph_rewrite_mean_seconds': mean_rewrite,
                           'quality_mean_pair_compute_seconds': mean_quality},
              'planned_new_generation_counts': dict(counts), 'generation_seconds_by_generator': generation,
              'point_seconds': {**point, 'total': sum(point.values())},
              'planning_range_seconds': [low, high],
              'gemma_length_sensitivity': {'estimated_nondecode_seconds': nondecode_estimate,
                                           'near_cap_generated_tokens': smoke['model']['max_new_tokens'] - 1,
                                           'near_cap_estimated_seconds_per_essay': gemma_near_cap_estimate,
                                           'method': 'Planning extrapolation only: max(0,observed_wall-observed_tokens/observed_generation_tps)+target_tokens/observed_generation_tps. Not independently timed prefill; retains cold-load overhead. Natural EOS still required before cap.'},
              'formula': 'Qwen90/Mistral90 at saved30-case means; Gemma120 at single cold-start development smoke wall time. Rewrite360 at mean of3 complete paragraph-pilot essay times (includes first-load overhead). Audit720 pairs (merge and v2b versus clean), clean computations may be cached, plus10s load. No old-Qwen rewrite or dev AI generation.',
              'range_rule': 'Generation lower0.8x point; upper=max(1.6x all-generation point,1.6x Qwen/Mistral plus Gemma extrapolated1535-token latency). Paragraph rewrite0.8-1.8x; CPU audit0.5-3x; merge/archival5-15min. Planning ranges, NOT confidence intervals.',
              'excluded': ['Already completed downloads and pilots', 'Later detector inference/calibration', 'Human review time'],
              'limitations': 'One Gemma development essay and3 rewrite essays only. Test tasks, paragraph counts, output length, thermal/memory pressure and competing apps can change runtime. Single-model-at-a-time GPU execution. Peak MLX memory is allocated unified memory, not independent VRAM.',
              'sources': [ref(p) for p in sources + [OUT / 'preflight/time_estimates.json', OUT / 'pilot_v2b/rewrite_summary.json',
                           OUT / 'pilot_v2b/quality_summary.json', OUT / 'gemma_smoke/smoke_summary.json']]}
    write_json(OUT / 'pilot_v2b/full_batch_time_budget_v2.json', budget)
    relevant = [f for f in old['frozen_files'] if f['path'] not in {
        'results/v3_expansion/corpora/prospective_generation_requests.jsonl',
        'results/v3_expansion/corpora/blind_review_selection20.json',
        'results/v3_expansion/pilot/inputs3.jsonl',
        'results/v3_expansion/scripts/run_pilot3.py'}]
    additional = [OUT / p for p in ('corpora/prospective_test_requests_v2.jsonl', 'corpora/blind_review_selection20_v2.json',
                  'registrations/pilot_v2b_registration.json', 'registrations/gemma_smoke_registration.json',
                  'pilot_v2b/rewrites3.jsonl', 'pilot_v2b/paragraph_calls.jsonl', 'pilot_v2b/quality3.jsonl',
                  'pilot_v2b/full_batch_time_budget_v2.json', 'gemma_smoke/download_receipt_parallel.json',
                  'gemma_smoke/generation.json', 'gemma_smoke/smoke_summary.json',
                  'scripts/v2b_protocol.py', 'scripts/run_v2b_small.py', 'scripts/pilot_quality_compat.py',
                  'scripts/finalize_v2b_preflight.py', 'verification/v2b_preexisting_files.json',
                  'registrations/gemma_smoke_transport_amendment.json', 'scripts/run_gemma_smoke_transport.py',
                  'pilot_v2b/qualitative_review.json')]
    additional += [ROOT / f['path'] for f in read_json(OUT / 'gemma_smoke/download_receipt_parallel.json')['files']]
    additional += [ROOT / 'humanizer_bench/attacks/sentence_merge.py']
    bindings = {f['path']: f for f in relevant}
    bindings.update({r['path']: r for r in map(ref, additional)})
    for asset in read_json(OUT / 'preflight/download_manifest.json')['models']:
        if asset['role'] == 'third_generator':
            bindings.update({f['path']: f for f in asset['files']})
    per_task = {}
    for task in ('asap2:23349', 'asap2:IN3_exploring_venus'):
        new = Counter(r['generator_key'] for r in requests if r['request']['task']['task_id'] == task)
        reused = Counter(r['generator_key'] for r in historical if r['task_id'] == task)
        per_task[task] = {'human_n': 60, 'ai_per_generator_n': 60,
                          'new_generation_n': {g: new[g] for g in ('qwen', 'mistral', 'gemma')},
                          'reused_generation_n': {g: reused[g] for g in ('qwen', 'mistral', 'gemma')}}
    registration = {**provenance('streamlined_batch3_registration_v2_draft'),
        'status': 'frozen_draft_awaiting_explicit_full_batch_approval', 'execution_authorized': False,
        'supersedes_draft': ref(OUT / 'registrations/v3_batch3_registration.json'),
        'work_packages': ['2.1', '2.3'], 'scheme': 'A_streamlined_by_maintainer',
        'approved_second_test': 'asap2:IN3_exploring_venus', 'cohorts': old['cohorts'],
        'development': {'task_id': 'asap2:23337', 'human_n': 60, 'new_main_ai_generation_n': 0,
                        'main_ai_rewrite_n': 0, 'purpose': 'Later WP2.2 human-only FPR threshold calibration; separately register before detector inference.'},
        'tests': per_task, 'new_generation_requests_n': 300, 'historical_ai_reuse_n': 60,
        'test_ai_originals_n': 360, 'test_humans_n': 120, 'development_humans_n': 60,
        'planned_unique_originals': 540, 'planned_test_unique_originals': 480,
        'models': old['models'], 'generation_seeds': {t: s for t, s in old['generation_seeds'].items() if t != 'asap2:23337'},
        'generation_request_manifest': ref(OUT / 'corpora/prospective_test_requests_v2.jsonl'),
        'conditions': {'clean': {'ai_n': 360, 'new_inference': False},
                       'sentence_merge': {'ai_n': 360, 'device': 'cpu', 'rate': 1.0, 'seed': 0,
                                          'class': 'humanizer_bench.attacks.sentence_merge.SentenceMergeAttack'},
                       'instruct_paraphrase_v2b': {'ai_n': 360, 'model': pilot['model'],
                                                 'protocol': pilot['rewrite_protocol'], 'cross_family': True}},
        'removed_compute': {'development_ai_generation': 180, 'development_strong_rewrite': 180,
                            'legacy_qwen_instruction_rewrite_on_expansion': 0,
                            'policy': 'No legacy Qwen instruction rewriting in this expanded matrix; historical archives retained only.'},
        'strong_rewrites_planned_n': 360, 'quality': pilot['quality'],
        'quality_audit_plan': {'reference': 'clean original keyed by source_request_id and actual text SHA256',
                               'conditions_audited': ['sentence_merge', 'instruct_paraphrase_v2b'], 'rows_n': 720,
                               'path': 'results/v3_expansion/rewrites_quality_v3.jsonl',
                               'clean_reuse': 'Compute and cache whole-text clean embedding/PPL once per original. No test detector scores used for quality choices.'},
        'pilot': {'registration': ref(OUT / 'registrations/pilot_v2b_registration.json'),
                  'engineering_gate_passed': quality_summary['engineering_gate_passed'],
                  'effective_edits': quality_summary['effective_edits'], 'n': 3,
                  'qualitative_review': ref(OUT / 'pilot_v2b/qualitative_review.json'),
                  'scope': 'Engineering gate passes, but single AI-assisted review finds substantive fidelity drift in all3 and Pythia PPL increases in all3. NOT fidelity-qualified. No automatic prompt revision; await maintainer review. Pilot/smoke excluded from full counts.'},
        'frozen_files': list(bindings.values()), 'future_text_hash_policy': old['future_text_hash_policy'],
        'failure_policy': 'Exclusive append-only archives. Preserve technical failures/partial outputs and all weak rewrites. No quality-based replacement, deletion, repair or regeneration. Freeze actual generation hashes before main rewriting. Context/cap failure requires a new explicit amendment, never silent truncation.',
        'preservation': {'baseline': ref(OUT / 'verification/v2b_preexisting_files.json'),
                         'original30_seeds': list(range(100, 130)), 'append_seeds_for_old_generators': list(range(130, 160)),
                         'policy': 'All preexisting files, original900 accepted files, approvedfig2/3/4 and older registrations immutable. New files only under results/v3_expansion/.'},
        'statistics': old['statistics'], 'detectors': [], 'threshold': None, 'later_default_threshold': 0.5,
        'threshold_transport': old['threshold_transport'],
        'blind_review_selection': ref(OUT / 'corpora/blind_review_selection20_v2.json'), 'human_review_ratings': None,
        'time_budget': ref(OUT / 'pilot_v2b/full_batch_time_budget_v2.json'), 'remote_ci': 'Disabled. Local only, no push/PR.',
        'approval_required_before': ['All300 main test generations', 'All360 main paragraph rewrites', 'Any study detector scoring/calibration'],
        'execution_code_policy': 'This draft locks inputs/protocol, not an unimplemented main runner. Before an approved main run, bind the actual runner code hash in an append-only execution registration without changing these inputs or protocol.'}
    write_json(OUT / 'registrations/v3_batch3_registration_v2.json', registration)
    write_json(OUT / 'registrations/v2b_registration_hashes.json', {
        'pilot': ref(OUT / 'registrations/pilot_v2b_registration.json'),
        'gemma_smoke': ref(OUT / 'registrations/gemma_smoke_registration.json'),
        'batch3_v2': ref(OUT / 'registrations/v3_batch3_registration_v2.json')})
    print('Frozen approval-gated v2 draft; budget hours', sum(point.values()) / 3600,
          'range', [low / 3600, high / 3600])


if __name__ == '__main__':
    main()
