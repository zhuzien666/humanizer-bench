"""Prospective developer-only protocol; no held-out scoring authorization."""
import ast
from pathlib import Path
from b4_common import ROOT, OUT, AREA, provenance, read_json, ref, sha, write_json


def main():
    catalog = read_json(AREA / 'model_catalog.json')
    download = read_json(AREA / 'download_manifest.json')
    assert download['status'] == 'completed'
    specs = {
        'fast': {'model_id': 'distilbert/distilgpt2', 'revision': '2290a62682d06624634c1f46a6ad5be0f47f38aa',
                 'parameters': {'model_name': 'distilbert/distilgpt2', 'revision': '2290a62682d06624634c1f46a6ad5be0f47f38aa',
                                'max_length': 512, 'criterion_threshold': -0.3237347833091946, 'precision_audit': True}},
        'hc3': {'model_id': 'Hello-SimpleAI/chatgpt-detector-roberta', 'revision': 'd2b342c61775d5dd0221808a79983ed3b86ffd86',
                'parameters': {'revision': 'd2b342c61775d5dd0221808a79983ed3b86ffd86', 'max_tokens': 512}},
        **{role: {k: catalog['models'][role][k] for k in ('model_id', 'revision')} for role in ('radar', 'desklib')}}
    cached = {}
    for key in ('fast', 'hc3'):
        spec = specs[key]
        snapshot = Path.home() / '.cache/huggingface/hub' / ('models--' + spec['model_id'].replace('/', '--')) / 'snapshots' / spec['revision']
        files = [{'filename': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(snapshot.iterdir()) if p.is_file()]
        cached[key] = {**spec, 'location': 'Existing HuggingFace snapshot, read only', 'files': files}
    write_json(AREA / 'legacy_cached_assets.json', cached)
    utils = ROOT / '.venv/lib/python3.12/site-packages/mlx_lm/utils.py'
    tree = ast.parse(utils.read_text())
    remapping = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and
                     any(isinstance(t, ast.Name) and t.id == 'MODEL_REMAPPING' for t in node.targets))
    assert not catalog['installed_mlx_lm']['classic_falcon_module_present'] and 'falcon' not in remapping
    write_json(AREA / 'binoculars_feasibility.json', {
        **provenance('binoculars_native_pair_4bit_mlx_compatibility_gate'), 'status': 'native_pair_not_selected',
        'author_implementation': catalog['binoculars_author_implementation'],
        'native_model_pair': {k: catalog['models'][k] for k in ('binoculars_observer', 'binoculars_performer')},
        'installed_mlx_utils': ref(utils), 'installed_mlx_version': '0.32.4', 'installed_mlx_lm_version': '0.32.2',
        'classic_falcon_module_present': False, 'classic_falcon_remapped': False,
        'searches': catalog['queries'],
        'reason': 'Author pair uses classic model_type=falcon; installed loader dynamically imports mlx_lm.models.falcon, which is absent and has no remapping. Searches returned Falcon3/Mamba/H1 variants, not a verified converted original Falcon7B base/instruct pair. Do not substitute a different pair and call it the original implementation.',
        'memory_scope': 'Two original7B models at bf16 need roughly28GB just for weights, above16GiB. A hypothetical4-bit pair could have smaller weights, but no actual memory/speed claim is made without a compatible verified implementation. No large native weight download or OOM trial.',
        'fallback_selected_before_scores': specs['desklib'], 'fallback_family': 'DeBERTa-v3-large with attention-mask mean pooling and sigmoid head',
        'scope': 'Current installed native-pair feasibility gate, NOT a claim that every possible quantized Binoculars adaptation is impossible.'})
    files = [AREA / name for name in ('model_catalog.json', 'download_manifest.json', 'legacy_cached_assets.json',
                                      'input_manifest.json', 'dev_humans60.jsonl', 'test1200_manifest.jsonl',
                                      'legacy_overlap_plan.json', 'binoculars_feasibility.json')]
    files += list((AREA / 'scripts').glob('*.py'))
    files += [ROOT / 'humanizer_bench/detectors' / name for name in ('base.py', 'fulltext.py', 'fast_detect_gpt.py', 'hc3_roberta.py')]
    files += [ROOT / 'humanizer_bench/_deps.py', OUT / 'scripts/expansion_common.py', utils]
    files += [ROOT / f['path'] for model in download['models'] for f in model['files']]
    files += [AREA / 'references/radar_space_app.py', AREA / 'references/desklib_README.md']
    registration = {**provenance('prospective_batch4_development_only_registration'),
        'status': 'frozen_before_any_new_development_model_score',
        'development_scoring_authorized': True, 'test_scoring_authorized': False,
        'development': read_json(AREA / 'input_manifest.json')['development'], 'detectors': specs,
        'score_contract': {'adaptation': 'Existing FullTextDetector fulltext_charmean_v1 unchanged',
                           'max_tokens': 512, 'special_tokens_included_in_budget': True, 'overlap': 0,
                           'aggregation': 'Python-character-weighted arithmetic mean including neutral chunks; exact opposing-evidence aggregate tie handled by unchanged core wrapper.',
                           'native_truncation': 'No omitted text; Fast native truncation option is inert because all chunks are prevalidated<=512.',
                           'device': 'cpu', 'dtype': 'float32 model forward; unchanged Fast float64 analytic moment reduction',
                           'torch_threads': 4, 'seed': 0, 'trust_remote_code': False,
                           'loading_gate': 'All trainable classifier weights loaded, no missing/mismatched keys; only legacy RADAR position_ids buffer may be ignored.',
                           'radar_ai_class': 'Author official Space exp(log_softmax(logits)[:,0])',
                           'desklib_head': 'Published local wrapper, DeBERTa-v3-large masked mean pooling plus linear1-logit sigmoid; not an AutoSequenceClassification pooler replacement.'},
        'threshold_rule_frozen_before_scores': {'space': 'Final adapted full-document score, never native criterion/logit',
            'cal_fpr_strict': 'Ascending S_(1)<=...<=S_(60), tau=S_(60), zero development accusations under strict>tau.',
            'cal_fpr05': 'tau=S_(57) (zero-based sorted[56]); at most3/60 strictly greater, ties may give fewer; never interpolate, jitter, force exactly3, or extrapolate1%FPR.',
            'default_0.5': .5, 'neutral': 'score==0.5 is always abstention and never accusation at ANY threshold, including tau<0.5. Keep all60 in FPR denominator.',
            'decision': 'score!=0.5 AND score>tau', 'population_scope': 'Empirical developer operating points, not population FPR guarantees. Report actual counts, Wilson95% and abstention beside FPR.'},
        'smoke': {'new_detectors': ['radar', 'desklib'], 'n_each': 3, 'sample_rule': 'First3 fixed developer IDs, not selected by score.',
                  'technical_gate_only': {'max_peak_process_rss_gib': 12, 'max_mean_seconds_per_document': 15},
                  'reuse': 'Save3 scores once and reuse as part of60; exactly240 distinct development document scores total, not246. No quality/FPR-based detector selection.'},
        'binoculars_decision': ref(AREA / 'binoculars_feasibility.json'),
        'test_input_plan': ref(AREA / 'input_manifest.json'), 'test_scores_permitted_now': 0,
        'model_policy': 'No training, threshold tuning on test, score-based sample filtering, precision changes or weight substitution.',
        'failure_policy': 'Save failed report/partial state and stop; compatible API recovery requires an append-only pre-score amendment. Never overwrite prior scores or existing archives.',
        'future_registration': 'results/v3_expansion/registrations/v3_batch4_registration.json with actual development thresholds and execution_authorized=false.',
        'frozen_files': [ref(p) for p in files], 'preservation_baseline': ref(AREA / 'verification/preexisting_research_files.json')}
    write_json(OUT / 'registrations/v3_batch4_development_registration.json', registration)
    print('Frozen four-detector developer-only protocol;60humans, first3smoke, no test scoring authorized.')


if __name__ == '__main__':
    main()
