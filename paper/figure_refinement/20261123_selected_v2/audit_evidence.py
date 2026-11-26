"""Verify saved-score interpretations before selecting focused figure views."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECORDS = ROOT / 'results/figure_redesign/20261123_selected_v2'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'paper/figure_candidates/20261123_round2'))
import generate_candidates as previous
sys.path.insert(0, str(ROOT / 'results/v3_expansion/batch4/scripts'))
from b4x_common import canonical, sha_bytes, verify_authorization
from humanizer_bench.metrics import roc_auc


def save(name, value):
    (RECORDS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def reference(path):
    return {'path': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def summary(rows):
    human = [r for r in rows if r['label'] == 0]
    ai = [r for r in rows if r['label'] == 1]
    def rate(subset, key):
        return {'numerator': sum(r[key] > .5 for r in subset), 'denominator': len(subset)}
    labels = [r['label'] for r in rows]
    return {'human_n': len(human), 'ai_n': len(ai),
            'first_fpr': rate(human, 'first'), 'full_fpr': rate(human, 'full'),
            'first_recall': rate(ai, 'first'), 'full_recall': rate(ai, 'full'),
            'first_auc': roc_auc(labels, [r['first'] for r in rows]),
            'full_auc': roc_auc(labels, [r['full'] for r in rows]),
            'ai_multichunk': sum(r['chunks'] > 1 for r in ai),
            'ai_score_changes': sum(abs(r['first']-r['full']) > 1e-12 for r in ai),
            'ai_decision_flips': sum((r['first']>.5) != (r['full']>.5) for r in ai),
            'ai_first_positive_full_negative': sum(r['first']>.5 and r['full']<=.5 for r in ai),
            'ai_first_negative_full_positive': sum(r['first']<=.5 and r['full']>.5 for r in ai),
            'max_abs_ai_score_change': max(abs(r['first']-r['full']) for r in ai),
            'first_abstentions': sum(r['first']==.5 for r in rows),
            'full_abstentions': sum(r['full']==.5 for r in rows)}


def main():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    try:
        historical = []
        for source in previous.HISTORY['chunk_aggregation_sensitivity']['cells']:
            g, d, a = source['generator'], source['detector_index'], source['attack_index']
            rows = previous.RAW['groups'][g][d, a]
            data = [{'label': r['label'], 'first': r['details']['chunks'][0]['score'],
                     'full': r['score'], 'chunks': len(r['details']['chunks'])} for r in rows]
            result = summary(data)
            for prefix, strategy in [('first', 'first_chunk_only'), ('full', 'char_weighted_mean')]:
                saved = source['strategies'][strategy]
                for metric in ['fpr', 'recall']:
                    assert result[f'{prefix}_{metric}'] == {k: saved[metric][k] for k in ['numerator', 'denominator']}
                assert math.isclose(result[f'{prefix}_auc'], saved['auc']['estimate'], abs_tol=1e-15)
            historical.append({'detector': previous.DETECTORS[d], 'generator': g,
                               'condition': source['condition'], **result,
                               'archived_first_minus_fulltext': source['first_minus_fulltext']})

        verify_authorization()
        gate = ROOT / 'results/v3_expansion/batch4/execution/history_gate_passed.json'
        assert gate.is_file()
        archive = ROOT / previous.STATS['score_archive']['path']
        assert reference(archive) == previous.STATS['score_archive']
        manifest_path = ROOT / 'results/v3_expansion/batch4/test1200_manifest.jsonl'
        sources = {r['sample_id']: r for r in map(json.loads, manifest_path.read_text().splitlines())}
        assert len(sources) == 1200
        groups = defaultdict(list)
        seen = set()
        record_count = 0
        for line in archive.read_text().splitlines():
            row = json.loads(line)
            assert row['record_sha256'] == sha_bytes(canonical({k:v for k,v in row.items() if k!='record_sha256'}))
            ident, payload = row['identity'], row['payload']
            source = sources[ident['sample_id']]
            key = ident['detector_key'], ident['sample_id']
            assert key not in seen
            seen.add(key)
            assert all(ident[k] == source[k] for k in ['label', 'task_id', 'condition', 'text_sha256'])
            chunks = payload['details']['chunks']
            text = ''.join(c['text'] for c in chunks)
            assert hashlib.sha256(text.encode()).hexdigest() == source['text_sha256']
            position = 0
            for chunk in chunks:
                assert chunk['start'] == position and chunk['end']-chunk['start'] == len(chunk['text'])
                assert 0 < chunk['tokens'] <= 512
                position = chunk['end']
            rebuilt = math.fsum((c['end']-c['start'])*c['score'] for c in chunks) / len(text)
            assert math.isclose(rebuilt, payload['score'], abs_tol=1e-12)
            datum = {'label': ident['label'], 'first': chunks[0]['score'], 'full': payload['score'],
                     'chunks': len(chunks), 'source_id': source['source_id'],
                     'sample_id': source['sample_id'], 'generator': source.get('generator_key')}
            groups[ident['task_id'], ident['detector_key'], ident['condition']].append(datum)
            record_count += 1
        assert record_count == len(seen) == 4800
        expanded = []
        task_view = {'asap2:23349':'cars_full60', 'asap2:IN3_exploring_venus':'venus_full60'}
        for task, view in task_view.items():
            for detector in previous.DETECTORS:
                humans = groups[task, detector, 'human']
                assert len(humans) == 60
                for condition in previous.CONDITIONS:
                    for generator in ['qwen', 'mistral', 'gemma']:
                        ai = [r for r in groups[task, detector, condition] if r['generator'] == generator]
                        assert len(ai) == 60
                        result = summary(humans+ai)
                        saved = next(c for c in previous.STATS['cells'] if c['view']==view and c['generator']==generator
                                     and c['detector']==detector and c['condition']==condition and c['working_point']=='default_0.5')
                        assert result['full_recall']['numerator'] == saved['ai_recall']['numerator']
                        assert result['full_fpr']['numerator'] == saved['human_fpr']['numerator']
                        assert math.isclose(result['full_auc'], saved['auroc']['estimate'], abs_tol=1e-15)
                        expanded.append({'task': task, 'detector': detector, 'generator': generator,
                                         'condition': condition, **result})

        models = previous.RAW['summaries']['qwen']['models'][:2]
        for detector, model in zip(['fast', 'hc3'], models):
            assert model['underlying']['model_id'] == previous.REG['detectors'][detector]['model_id']
            assert model['underlying']['revision'] == previous.REG['detectors'][detector]['revision']
            assert model['adaptation'] == 'fulltext_charmean_v1' and model['max_tokens'] == 512
        assert models[0]['underlying']['criterion_threshold'] == previous.REG['detectors']['fast']['parameters']['criterion_threshold']
        save('first_fulltext_audit.json', {'status':'completed', 'utc_timestamp':started.isoformat(),
             'kind':'read_only_saved_chunk_sensitivity_verification', 'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip(),
             'inputs':[reference(p) for p in [archive,manifest_path,gate,previous.STATISTICS,previous.REGISTRATION,
                        previous.BUNDLE, previous.MINING/'chunk_aggregation_sensitivity.json']],
             'score_records_verified':record_count, 'split':'Frozen historical and expanded held-out tests; not pooled together',
             'actual_sizes':{'historical_per_generator':{'human':30,'ai':30},'expanded_per_task_generator':{'human':60,'ai':60}},
             'threshold':.5,'threshold_rule':'strict >; neutral .5 not accused', 'historical':historical,'expanded':expanded,
             'historical_calibration_line_compatibility':{'model_ids_revisions_and_fast_native_cutoff':'identical',
                'aggregation':'fulltext_charmean_v1; 512 token budget, zero overlap',
                'historical_replay_gate':reference(gate),
                'interpretation':'Development-frozen thresholds may be overlaid as post-hoc references, not portrayed as thresholds used in the original historical experiment.'},
             'source_bootstrap':{'resamples':4000,'seed':0,'new_resampling':False},
             'library_versions':previous.runtime_versions(),'models':previous.REG['detectors'],
             'no_model_inference':True,'no_network':True,'wall_clock_seconds':time.perf_counter()-clock})
        print('Historical first/full rates and AUROCs verified from saved chunks.')
        for c in historical:
            print('OLD',c['detector'],c['generator'],c['condition'],
                  'recall',c['first_recall']['numerator'],c['full_recall']['numerator'],
                  'flips',c['ai_decision_flips'],'score_changes',c['ai_score_changes'],
                  'auc',round(c['first_auc'],4),round(c['full_auc'],4))
        print('Expanded results with any AI decision flips at 0.5:')
        for c in expanded:
            if c['ai_decision_flips']:
                print('NEW',c['task'],c['detector'],c['generator'],c['condition'],
                      c['first_recall']['numerator'],c['full_recall']['numerator'],'flips',c['ai_decision_flips'])
    except BaseException as error:
        save('evidence_audit_failure.json',{'status':'failed','error_type':type(error).__name__,
              'error':str(error),'utc_timestamp':started.isoformat(),'wall_clock_seconds':time.perf_counter()-clock})
        raise


if __name__ == '__main__':
    main()
