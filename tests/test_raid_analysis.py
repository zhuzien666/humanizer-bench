"""RAID must resample source pairs independently within each fixed domain."""

from collections import Counter

import pytest

from humanizer_bench.metrics import accuracy, bootstrap_ci, bootstrap_ci_diff


def test_stratum_constant_accuracy_has_no_allocation_uncertainty():
    truth, predictions = [0] * 6, [0, 0, 1, 1, 1, 1]
    strata = ["news"] * 2 + ["reviews"] * 4
    assert bootstrap_ci(accuracy, truth, predictions, strata=strata,
                        n_bootstrap=80, seed=3) == (2 / 6, 2 / 6)
    assert bootstrap_ci_diff(accuracy, truth, predictions, [1] * 6,
                             strata=strata, n_bootstrap=80, seed=3) == (2 / 6, 2 / 6)
    ordinary = bootstrap_ci(accuracy, truth, predictions, n_bootstrap=80, seed=3)
    assert ordinary[0] < ordinary[1]


def test_strata_preserve_sizes_but_do_not_form_fixed_cross_domain_superblocks():
    draws = []

    def observe(truth, _):
        draws.append(truth)
        return 0.0

    domains = ["news", "news", "reviews", "reviews"]
    bootstrap_ci(observe, [0, 1, 2, 3], [0] * 4, strata=domains,
                 n_bootstrap=64, seed=4)
    assert all(Counter(domains[i] for i in draw) == Counter(domains) for draw in draws)
    assert any(Counter(i for i in draw if i < 2)
               != Counter(i - 2 for i in draw if i >= 2) for draw in draws)


def test_paired_stratified_difference_cancels_shared_uncertainty():
    truth = [0] * 8
    a = [0, 1, 0, 1, 0, 0, 1, 1]
    strata = ["news"] * 4 + ["reviews"] * 4
    marginal = bootstrap_ci(accuracy, truth, a, strata=strata, n_bootstrap=80, seed=1)
    assert marginal[0] < marginal[1]
    assert bootstrap_ci_diff(accuracy, truth, a, a, strata=strata,
                             n_bootstrap=80, seed=1) == (0.0, 0.0)


def test_stratified_drop_is_not_subtracted_marginal_endpoints():
    truth, b = [0] * 8, [0, 1, 2, 3, 0, 1, 2, 3]
    a, strata = [value + 2 for value in b], ["news"] * 4 + ["reviews"] * 4
    mean = lambda _, values: sum(values) / len(values)
    paired = bootstrap_ci_diff(mean, truth, a, b, strata=strata, n_bootstrap=80, seed=1)
    first = bootstrap_ci(mean, truth, a, strata=strata, n_bootstrap=80, seed=1)
    second = bootstrap_ci(mean, truth, b, strata=strata, n_bootstrap=80, seed=1)
    assert paired == (2.0, 2.0)
    assert (first[0] - second[1], first[1] - second[0]) != paired


@pytest.mark.parametrize("function,extra", [(bootstrap_ci, ()), (bootstrap_ci_diff, ([0, 1],))])
def test_optional_strata_validate_unit_alignment(function, extra):
    with pytest.raises(ValueError, match="strata.*length"):
        function(accuracy, [0, 1], [0, 1], *extra, strata=["news"])
    with pytest.raises(ValueError, match="strata.*hashable"):
        function(accuracy, [0, 1], [0, 1], *extra, strata=[["news"], ["reviews"]])


def test_explicit_none_matches_default_and_mixed_hashable_strata_are_supported():
    truth, pred = [0, 0, 1, 1], [0, 1, 0, 1]
    assert bootstrap_ci(accuracy, truth, pred, seed=7) == bootstrap_ci(
        accuracy, truth, pred, seed=7, strata=None)
    assert bootstrap_ci_diff(accuracy, truth, pred, truth, seed=7) == bootstrap_ci_diff(
        accuracy, truth, pred, truth, seed=7, strata=None)
    result = bootstrap_ci(accuracy, truth, pred, strata=[("news", 1)] * 2 + [None] * 2,
                          n_bootstrap=80, seed=2)
    assert result[0] <= result[1]


from copy import deepcopy
from collections import Counter
import hashlib
import json

import pytest

from scripts import analyze_raid as raid
from scripts import analyze_p1 as audit
from scripts import analyze_p3 as p3
from scripts.run_experiment import _corpus_info
from humanizer_bench.datasets import SavedCorpusDataset


@pytest.fixture
def raid_archives(tmp_path):
    def write_json(path, value):
        path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False))
        return audit._hash(path)

    def write_rows(path, rows):
        path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows))
        return {'schema_version': 1, 'path': path.name, 'sha256': audit._hash(path),
                'row_count': len(rows), 'expected_rows': len(rows), 'complete': True}

    metadata=[]
    for pair in range(500):
        domain='news' if pair<250 else 'reviews'
        for label in (0,1):
            text=(f'Human\u2028source passage {pair}.' if label==0 else f'A deliberately longer machine source passage {pair}.')
            human_id,ai_id=f'human-{pair}',f'ai-{pair}'
            raid_id=human_id if label==0 else ai_id
            metadata.append({'row_id':len(metadata),'label':label,'source':f'liamdugan/raid:{domain}:{"human" if label==0 else "gpt3"}',
                'text':text,'text_sha256':hashlib.sha256(text.encode()).hexdigest(),'pair_id':f'raid:{domain}:{human_id}',
                'domain':domain,'title':f'Title {pair}','raid_id':raid_id,'adv_source_id':raid_id,
                'source_id':human_id,'human_source_id':human_id,'ai_generation_id':ai_id,'model':'human' if label==0 else 'gpt3',
                'decoding':'' if label==0 else 'sampling','repetition_penalty':'' if label==0 else 'no','attack':'none','fold':pair%5})
    corpus=tmp_path/'raid.corpus.jsonl';manifest=write_rows(corpus,metadata)
    write_json(tmp_path/'raid.json',{'status':'completed','config':{'pairs_per_domain':250},'corpus_artifact':manifest})
    config={'dataset':{'name':'hf-matched','params':{'path':str(corpus),'sha256':audit._hash(corpus)}},
        'threshold':.5,'seed':0,'detectors':[{'name':n,'params':{}} for n in ('heuristic','perplexity','fast_detect_gpt')],
        'attacks':[{'name':n,'params':{}} for n in ('sentence_merge','noise','back_translation','synonym','instruct_paraphrase')]}
    config['detectors'][2]['params']={'model_name':'fixture-model','revision':'a'*40,'max_length':512,'criterion_threshold':0.,'precision_audit':True}
    scores=[]
    for d,detector in enumerate(config['detectors']):
        for a in (None,*range(5)):
            for original in metadata:
                row={k:original[k] for k in ('row_id','label','source','text','text_sha256')}
                row.update(detector_index=d,detector=detector['name'],attack_index=a,condition='clean' if a is None else config['attacks'][a]['name'],score=.9 if row['label'] else .1,prediction=row['label'],abstained=False)
                if d==2:row['details']={'raw_discrepancy':1. if row['label'] else -1.,'criterion_threshold':0.,'reference_float32':{'raw_discrepancy32':1. if row['label'] else -1.,'status':'valid'}}
                scores.append(row)
    rewrites=[{**row,'attack_index':a,'attack':attack['name'],'clean_text':row['text'],'clean_sha256':row['text_sha256']} for a,attack in enumerate(config['attacks']) for row in metadata if row['label']]
    source={'status':'completed','config':config,'models':[],'provenance':{'versions':{}},'corpus':_corpus_info(list(SavedCorpusDataset(str(corpus),audit._hash(corpus)))),
            'score_artifact':write_rows(tmp_path/'scores.jsonl',scores),'rewrite_artifact':write_rows(tmp_path/'rewrites.jsonl',rewrites),'results':[]}
    for d,detector in enumerate(config['detectors']):
        for a,attack in enumerate(config['attacks']):
            source['results'].append({'detector':detector['name'],'attack':attack['name'],'n':1000,'acc_clean':1.,'acc_attacked':1.,'drop':0.,'fpr_clean':0.,'fpr_attacked':0.,'auc_clean':1.,'auc_attacked':1.,'abstention_clean':0.,'abstention_attacked':0.})
    experiment=tmp_path/'raid_experiment.json';write_json(experiment,source)
    reference=tmp_path/'p2.json';write_json(reference,{'status':'completed','gate':{'gate_passed':True},'config':{'model':config['detectors'][2]['params']},'calibration':{'criterion_threshold':0.,'reference_float32':{'complete':True,'criterion_threshold':0.}}})
    return experiment,reference,metadata


def test_complete_raid_uses_source_blocks_and_declared_strata_for_every_drop(raid_archives,tmp_path,monkeypatch):
    calls=[]
    actual=raid.bootstrap_ci_diff
    def recorded(metric,truth,first,second,**kwargs):
        if metric is p3.block_accuracy:
            calls.append((len(truth),Counter(kwargs['strata']),all(len(block)==2 for block in truth)))
        return actual(metric,truth,first,second,**kwargs)
    monkeypatch.setattr(raid,'bootstrap_ci_diff',recorded)
    experiment,reference,_=raid_archives
    path=raid.analyze(experiment,p2_reference=reference,results_dir=tmp_path/'out',n_bootstrap=8,contrast_bootstrap=12)
    result=json.loads(path.read_text())
    assert result['status']=='completed' and result['pairing']['n_pairs']==500
    assert result['pairing']['equal_word_length_pairs']==0
    assert len(result['matrix'])==15 and len(result['contrasts'])==15
    assert result['analysis_config']['contrast_family_size']==15
    assert all(cell['drop']==0 and cell['ci_95']['drop']==[0.,0.] for cell in result['matrix'])
    assert all(row['familywise_ci_95']==[0.,0.] for row in result['contrasts'])
    assert set(result['by_domain'])=={'news','reviews'}
    assert all(len(domain['matrix'])==len(domain['contrasts_descriptive'])==15 for domain in result['by_domain'].values())
    assert len(calls)==45 and all(blocks_ok for _,_,blocks_ok in calls)
    assert sum(size==500 and counts=={'news':250,'reviews':250} for size,counts,_ in calls)==15
    assert all('pointwise_ci_95' not in row for domain in result['by_domain'].values() for row in domain['contrasts_descriptive'])


@pytest.mark.parametrize('mutation,match',[
    (lambda rows:rows[1].update(domain='reviews'),'domain'),
    (lambda rows:rows[1].update(source_id='wrong-parent'),'source'),
    (lambda rows:rows[1].update(decoding='greedy'),'condition'),
])
def test_pair_metadata_requires_real_parent_and_frozen_condition(raid_archives,mutation,match):
    _,_,metadata=raid_archives
    changed=deepcopy(metadata);mutation(changed)
    with pytest.raises(ValueError,match=match):raid.validate_source_pairs(changed,[list(range(i,i+2)) for i in range(0,1000,2)])


def test_archive_tampering_is_logged_and_stops_before_inference(raid_archives,tmp_path):
    experiment,reference,_=raid_archives
    source=json.loads(experiment.read_text());score=experiment.parent/source['score_artifact']['path'];score.write_text(score.read_text()+' ')
    with pytest.raises(ValueError,match='hash mismatch'):
        raid.analyze(experiment,p2_reference=reference,results_dir=tmp_path/'failed',n_bootstrap=8,contrast_bootstrap=12)
    saved=json.loads(next((tmp_path/'failed').glob('*.json')).read_text())
    assert saved['status']=='failed' and 'hash mismatch' in saved['error']['message']


def test_declared_four_control_archive_has_twelve_not_fifteen_contrasts(raid_archives,tmp_path):
    from humanizer_bench._jsonl import iter_jsonl
    experiment,reference,_=raid_archives
    source=json.loads(experiment.read_text())
    source['config']['attacks']=source['config']['attacks'][:4]
    source['results']=[row for index,row in enumerate(source['results']) if index%5<4]
    for key in ('score_artifact','rewrite_artifact'):
        path=experiment.parent/source[key]['path']
        kept=[row for row in iter_jsonl(path.read_bytes()) if row['attack_index'] is None or row['attack_index']<4]
        path.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in kept))
        source[key].update(sha256=audit._hash(path),row_count=len(kept),expected_rows=len(kept))
    experiment.write_text(json.dumps(source))
    output=raid.analyze(experiment,p2_reference=reference,results_dir=tmp_path/'four',n_bootstrap=4,contrast_bootstrap=6)
    result=json.loads(output.read_text())
    assert len(result['matrix'])==len(result['contrasts'])==12
    assert result['analysis_config']['contrast_family_size']==12
    assert all(row['family_size']==12 and row['per_contrast_family_confidence']==1-.05/12 for row in result['contrasts'])
