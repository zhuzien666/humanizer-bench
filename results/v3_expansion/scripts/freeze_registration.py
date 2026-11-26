"""Exclusive pre-inference registration. Does not authorize full Batch3 execution."""
from pathlib import Path
from expansion_common import ROOT, OUT, SOURCE, provenance, read_json, ref, write_json


def main():
    corpus = read_json(OUT / 'preflight/corpus_manifest.json')
    settings = read_json(OUT / 'preflight/settings.json')
    download = read_json(OUT / 'preflight/download_manifest.json')
    tokenizer = read_json(OUT / 'preflight/tokenizer_preflight.json')
    if download['status'] != 'completed' or tokenizer['status'] != 'passed':
        raise ValueError('Pinned assets and tokenizer preflight must pass before registration')
    frozen = [ref(OUT / name) for name in (
        'preflight/settings.json', 'preflight/model_catalog.json', 'preflight/task_candidates.json',
        'preflight/download_manifest.json', 'preflight/tokenizer_preflight.json',
        'preflight/cached_generation_assets.json', 'preflight/corpus_manifest.json',
        'preflight/venus_source_transcript.txt', 'corpora/tasks_v3.jsonl',
        'corpora/dev23337_humans60.jsonl', 'corpora/test23349_humans60.jsonl', 'corpora/test_venus_humans60.jsonl',
        'corpora/prospective_generation_requests.jsonl', 'corpora/historical_ai_reuse60.jsonl',
        'corpora/blind_review_selection20.json', 'pilot/inputs3.jsonl')]
    # Plotting/report scripts are not part of the prospective inference pipeline.
    for name in ('expansion_common.py', 'prepare_batch3.py', 'run_pilot3.py', 'pilot_quality.py'):
        frozen.append(ref(OUT / 'scripts' / name))
    frozen += [ref(ROOT / p) for p in ('humanizer_bench/mlx_generation.py', 'humanizer_bench/_deps.py')]
    frozen += [ref(SOURCE / 'asap2_ASAP_2_Final_github_train.zip'),
               ref(SOURCE / 'source_materials/IN3_exploring_venus.pdf')]
    frozen += list(corpus['old_generation_archives'].values())
    for model in download['models']:
        if model['role'] in ('strong_rewriter', 'semantic_encoder', 'fluency_reference'):
            frozen += model['files']
    pilot = {**provenance('prospective_development_pilot3_registration'),
        'status': 'frozen_before_inference', 'task_id': 'asap2:23337', 'split': 'development',
        'authorized_new_rewrites': 3, 'authorized_quality_pairs': 3, 'allow_test_generation': False,
        'allow_detector_scoring': False, 'allow_new_prompt_after_outputs': False,
        'pilot_input_rule': 'Qwen existing development seeds0,1 and Mistral seed0, chosen before new outputs. No test-score criterion.',
        'model': settings['rewriter_v2'], 'quality': settings['quality'], 'frozen_files': frozen,
        'failure_policy': 'Retain raw output/partial failure, stop on technical failure, never automatically retry or substitute a new sample/model/prompt.',
        'engineering_gate': 'All3 complete with natural EOS below2048 new tokens; all3 effective non-format edits under frozen rule. This does not certify semantic preservation or population edit coverage.',
        'human_review': 'Future20-case source IDs frozen now; human ratings unmeasured. Pilot notes are single AI-assisted observations only.',
        'detectors': [], 'attacks': ['instruct_paraphrase_v2'], 'actual_corpus_size': 3,
        'approval_boundary': 'After3 rewrites and their quality audit, stop and report for maintainer approval.'}
    pilot_path = OUT / 'registrations/pilot3_registration.json'
    write_json(pilot_path, pilot)
    catalog = {r['role']: r for r in read_json(OUT / 'preflight/model_catalog.json')['candidates']}
    registration = {**provenance('scheme_A_batch3_prospective_registration_draft'),
        'status': 'draft_inputs_and_protocol_frozen_awaiting_maintainer_confirmation',
        'execution_authorized': False, 'authorized_now': 'Only the separately registered3-case development pilot, not this full matrix.',
        'scheme': 'A', 'work_packages': ['2.1', '2.3'], 'cohorts': corpus['cohorts'],
        'per_task': {'human_n': 60, 'ai_per_generator_n': 60, 'generator_count': 3},
        'planned_unique_originals': corpus['future_unique_original_texts'],
        'new_generation_requests_n': corpus['new_ai_requests'], 'historical_ai_reuse_n': corpus['historical_ai_reuse_n'],
        'models': settings['models'], 'rewriter_v2': settings['rewriter_v2'], 'quality': settings['quality'],
        'generation_seeds': settings['generation_seeds'], 'frozen_files': frozen,
        'pilot_registration': ref(pilot_path), 'third_model_expected_weights': [f for f in catalog['third_generator']['files'] if f['filename'].endswith('.safetensors')],
        'third_model_download_policy': 'Config/tokenizer already fetched;5.2GB Gemma weights deferred until confirmation. Expected blobSHA256 and exact revision locked, no silent substitution.',
        'legacy_controls': {'conditions_retained': ['sentence_merge', 'instruct_paraphrase'],
            'existing_rewrites_reused': 120, 'new_rewrites_if_extending_both_controls_to_all_cohorts': 960,
            'scope': 'No legacy-control inference now. Retain existing controls and their known quality limits; do not relabel them qualified preserving humanizers.'},
        'strong_rewrites_planned_n': 540, 'pilot_rewrites_are_not_part_of_main_n': 3,
        'future_text_hash_policy': 'Human/task/request/history hashes are locked now. Outputs not yet generated cannot have genuine text hashes now. After approved generation, freeze every output/failure and its actual hash before rewriting the full fixed cohort; no score-dependent change, filtering or repeat generation.',
        'preservation': {'original30_seeds': list(range(100, 130)), 'append_seeds_for_old_generators': list(range(130, 160)),
                         'source_manifest': ref(OUT / 'verification/preexisting_files.json'),
                         'policy': 'All accepted input/output files immutable; only six expressly requested mining figure files may change, with old versions archived.'},
        'statistics': {'n_bootstrap': 4000, 'seed': 0, 'paired_changes': 'Same text indices, class-stratified paired bootstrap.',
                       'rates': 'Numerator, denominator, estimate and95% interval; FPR/Recall Wilson. No test-label threshold tuning.',
                       'scope': 'Few fixed tasks; text-level intervals do not establish task-population or author-population generalization.'},
        'detectors': [], 'threshold': None, 'later_default_threshold': .5,
        'threshold_transport': 'WP2.2/Batch4 requires separate development-only calibration and a new frozen transport registration. No calibration or detector scoring in this step.',
        'blind_review_selection': ref(OUT / 'corpora/blind_review_selection20.json'),
        'human_review_ratings': None, 'remote_ci': 'Not enabled; no push, PR or remote execution.',
        'approval_required_before': ['Full generation480 requests', 'Full strong rewriting540 requests', 'Legacy-control expansion960 rewrites', 'Any new detector inference']}
    path = OUT / 'registrations/v3_batch3_registration.json'
    write_json(path, registration)
    write_json(OUT / 'registrations/registration_hashes.json', {'pilot': ref(pilot_path), 'batch3': ref(path),
                'scope': 'Both files created exclusively before any new pilot output. Never overwrite consumed registrations.'})
    print('Frozen3-case pilot registration and approval-gated Batch3 draft')


if __name__ == '__main__':
    main()
