"""Append-only binding of actual test scoring and analysis before the first forward."""
from pathlib import Path
from b4x_common import *
from b4_common import write_json


def main():
    if AUTH.exists() or any((EXEC / 'scores').glob('*/*.json')):
        raise ValueError('Execution authorization is create-once and must precede every test forward')
    base = read_json(BASE)
    if base['execution_authorized'] is not False:
        raise ValueError('Accepted base registration must remain unchanged and unauthorized itself')
    frozen = {r['path']: r for r in base['frozen_files']}
    files = list((AREA / 'scripts').glob('b4x_*.py'))
    files += [AREA / 'scripts' / n for n in ('freeze_b4_execution.py', 'merge_blind_review.py', 'test_b4x_contract.py', 'finalize_b4_execution.py')]
    files += [BASE, AREA / 'execution/verification/preexisting_files.json',
              EXEC / 'verification/offline_plot_dependencies.json',
              OUT / 'rewrites_quality_v3.jsonl', OUT / 'batch3/blind_review_mapping20.json',
              ROOT / 'humanizer_bench/metrics/core.py']
    plan = read_json(AREA / 'legacy_overlap_plan.json')
    files += [ROOT / r['score_archive']['path'] for r in plan['legacy_archives']]
    frozen.update({r['path']: r for r in map(ref, files)})
    dependencies = read_json(EXEC / 'verification/offline_plot_dependencies.json')
    frozen.update({r['path']: r for r in dependencies['files']})
    for item in frozen.values():
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Accepted or execution binding differs: ' + item['path'])
    # Global cached assets are read-only. Record hashes and check them now and
    # at final acceptance without copying those weights into the project.
    cached = read_json(AREA / 'legacy_cached_assets.json')
    for model in cached.values():
        snapshot = Path.home() / '.cache/huggingface/hub' / ('models--' + model['model_id'].replace('/', '--')) / 'snapshots' / model['revision']
        for item in model['files']:
            if sha(snapshot / item['filename']) != item['sha256']:
                raise ValueError('Frozen legacy cached asset differs')
    snapshot = read_json(EXEC / 'verification/preexisting_files.json')
    changed = [r['path'] for r in snapshot['files'] if not (ROOT / r['path']).is_file() or sha(ROOT / r['path']) != r['sha256']]
    if changed:
        raise ValueError('Preexisting research/source file changed: ' + str(changed))
    authority = {**provenance('append_only_batch4_full_test_execution_authorization'),
        'execution_authorized': True, 'status': 'frozen_before_first_test_forward',
        'base_registration': ref(BASE), 'scope': 'User explicitly approved full Batch4 scoring and offline analysis; no Batch3 rewrites, retuning, remote CI or push.',
        'actual_test_documents': 1200, 'expected_detector_document_scores': 4800,
        'detectors_and_thresholds': 'Inherit exact detector revisions, factories, full float/hex thresholds and input list from unchanged base registration; no override.',
        'execution': {'device': 'cpu', 'dtype': 'float32; unchanged Fast analytic float64 reduction',
            'torch_threads': 4, 'seed': 0, 'model_order': list(KEYS), 'parallel_models': False,
            'network': 'offline environment plus blocked Python sockets; no weight conversion or downloads',
            'checkpoints': 'One immutable hashed JSON per detector/sample_id. Reuse completed checkpoints. Retain failures. Retry interrupted unfinished cases only; no successful-output selection.',
            'awake': 'caffeinate -dims where available, active process lifetime only'},
        'plotting_runtime': 'System Python3.9.6 with isolated cached Matplotlib3.9.4 wheels, extracted only inside Batch4; no network, no inference-library or environment modification.',
        'history_gate': {'first': True, 'inputs': 150, 'unique_scores': 300, 'legacy_comparisons': 480,
            'relative_tolerance': 1e-12, 'absolute_tolerance': 1e-12,
            'exact': ['default prediction', 'abstention', 'chunk start/end/text/tokens', 'neutral_character_fraction'],
            'chunk_scores': 'same1e-12 tolerance', 'runtime_metadata': 'timing is not chunk identity',
            'failure': 'Immediately stop all further inference and analysis; immutable failed receipt; report to user. Never loosen tolerance or rebaseline.',
            'reuse_passed_scores': True},
        'offline_analysis': {'working_points': ['default_0.5', 'cal_fpr_strict', 'cal_fpr05'],
            'decision': 'score != 0.5 AND score > threshold, neutral kept in denominators',
            'views': ['cars_full60 (3 families)', 'venus_full60 (3 families)',
                      'cars_legacy30 (Qwen+Mistral only, new v2b applied to old sources)', 'cars_qm_full60 (matched family composition)'],
            'groups': 'pooled and each available generator, all3 conditions',
            'bootstrap': {'draws': 4000, 'seed': 0, 'strata': 'human then AI', 'paired_unit': 'frozen source_id',
                'method': 'Percentile, same class draws for both conditions; Python Random and floor percentiles match existing metrics.core'},
            'rates_ci': 'Wilson95% with explicit numerator/denominator and abstention',
            'auroc_ci': 'Class-stratified bootstrap95%, wins/ties/losses and half-tie numerator over Human×AI pairs. No Wilson: dependent pairs are not independent Bernoulli observations.',
            'transition_direction': 'rows before accusation0/1, columns after accusation0/1; report both losses1->0 and recoveries0->1, net after-before',
            'threshold_transport': 'Dev fitted FPR vs held-out actual FPR, plus paired default-to-frozen threshold recall/FPR changes; no population guarantee.',
            'limitations': 'All360 v2b retained irrespective of edit/quality metrics; no strict fidelity claim; no human ratings supplied yet; nested original30/full60 descriptive only; pointwise CIs.'},
        'blind_review_join': 'Independent offline CLI validates complete20-case ratings, source hashes and joins frozen mapping/three-axis audit/all4 detector flips; no invented scores.',
        'protected_preexisting_files': len(snapshot['files']), 'preexisting_files_changed_before_execution': changed,
        'new_output_root': 'results/v3_expansion/batch4/', 'remote_ci': False, 'push': False,
        'frozen_files': sorted(frozen.values(), key=lambda r: r['path'])}
    write_json(AUTH, authority)
    print('Frozen execution_authorized=true append-only addendum:', ref(AUTH), flush=True)


if __name__ == '__main__':
    main()
