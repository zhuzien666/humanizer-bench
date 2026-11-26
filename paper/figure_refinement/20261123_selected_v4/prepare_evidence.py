"""Read-only bindings for the fourth figure refinement."""
from collections import Counter
from datetime import datetime, timezone
import csv
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'results/figure_redesign/20261123_selected_v4'
REVIEW=ROOT/'results/v3_expansion/batch4/review_packages/review_20261122T214723Z'
sys.path.insert(0,str(ROOT/'results/v3_expansion/batch4/scripts'))
from b4x_stats import proportion
from scipy.stats import spearmanr


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(path):return {'path':str(path.relative_to(ROOT)),'sha256':sha(path)}


def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    start,clock=datetime.now(timezone.utc),time.perf_counter()
    try:
        evidence=json.loads((ROOT/'results/figure_redesign/20261123_selected_v2/first_fulltext_audit.json').read_text())
        for item in evidence['inputs']:assert ref(ROOT/item['path'])==item
        stats=json.loads((ROOT/'results/v3_expansion/batch4/batch4_statistics.json').read_text())
        registration=json.loads((ROOT/'results/v3_expansion/registrations/v3_batch4_registration.json').read_text())
        manifest_path=ROOT/'results/v3_expansion/batch4/test1200_manifest.jsonl'
        sources={r['sample_id']:r for r in map(json.loads,manifest_path.read_text().splitlines())}
        archive_path=ROOT/stats['score_archive']['path'];assert ref(archive_path)==stats['score_archive']
        archive=[json.loads(line) for line in archive_path.read_text().splitlines()]
        scores={(r['identity']['detector_key'],r['identity']['sample_id']):r['payload'] for r in archive}
        assert len(scores)==len(archive)==4800
        task='asap2:23349'
        detectors=['fast','hc3','radar']
        conditions=['clean','sentence_merge','instruct_paraphrase_v2b']
        fig5=[]
        for detector in detectors:
            for condition,metric in [('human','human_fpr')]+[(c,'ai_recall') for c in conditions]:
                subset=sorted([s for s in sources.values() if s['task_id']==task and s['condition']==condition
                     and (s['label']==0 if condition=='human' else s['generator_key']=='mistral')],key=lambda s:s['source_id'])
                assert len(subset)==60
                first=[scores[detector,s['sample_id']]['details']['chunks'][0]['score'] for s in subset]
                full=[scores[detector,s['sample_id']]['score'] for s in subset]
                values={key:proportion(sum(x>.5 for x in vector),len(vector)) for key,vector in [('first',first),('full',full)]}
                original=next(c for c in stats['cells'] if c['view']=='cars_full60' and c['detector']==detector
                     and c['generator']=='mistral' and c['working_point']=='default_0.5'
                     and c['condition']==('clean' if condition=='human' else condition))
                assert values['full']==original[metric]
                previous=next(c for c in evidence['expanded'] if c['task']==task and c['detector']==detector
                    and c['generator']=='mistral' and c['condition']==('clean' if condition=='human' else condition))
                assert values['first']['numerator']==previous['first_fpr' if condition=='human' else 'first_recall']['numerator']
                assert not any(x==.5 for x in first+full)
                fig5.append({'detector':detector,'condition':condition,'metric':metric,**values})
        maximum=json.loads((ROOT/'results/figure_redesign/20261123_selected_v3/case_analysis.json').read_text())
        selected=next(c for c in fig5 if c['detector']=='radar' and c['condition']=='instruct_paraphrase_v2b')
        assert selected['first']==maximum['estimates']['first_recall'] and selected['full']==maximum['estimates']['full_recall']

        names=[('qwen','sentence_merge'),('qwen','instruct_paraphrase_v2b'),
               ('mistral','sentence_merge'),('mistral','instruct_paraphrase_v2b')]
        transitions=[]
        for detector in ['hc3','radar']:
            for generator,condition in names:
                selected_sources=[s for s in sources.values() if s['task_id']==task and s['label']==1
                    and s['generator_key']==generator and s['condition']==condition]
                assert len(selected_sources)==60
                before=[scores[detector,'ai:'+s['source_id']+':clean']['score'] for s in selected_sources]
                after=[scores[detector,s['sample_id']]['score'] for s in selected_sources]
                lost=sum(a>.5 and b<=.5 for a,b in zip(before,after))
                recovered=sum(a<=.5 and b>.5 for a,b in zip(before,after))
                source=next(c for c in stats['rewrite_effects'] if c['view']=='cars_full60' and c['generator']==generator
                    and c['detector']==detector and c['working_point']=='default_0.5' and c['after_condition']==condition)
                assert lost==source['ai_transitions']['losses_1_to_0']
                assert recovered==source['ai_transitions']['recoveries_0_to_1']
                transitions.append({'detector':detector,'generator':generator,'condition':condition,
                    'lost':lost,'recovered':recovered,'n':60,'clean_positive':sum(s>.5 for s in before),
                    'after_positive':sum(s>.5 for s in after)})
        assert all(any(c['lost']>0 and c['recovered']>0 for c in transitions if c['detector']==d) for d in ['hc3','radar'])

        summary=json.loads((REVIEW/'human_review_summary.json').read_text())
        assert ref(ROOT/summary['human_ratings_source']['path'])==summary['human_ratings_source']
        joined_path=ROOT/summary['join']['path'];assert ref(joined_path)==summary['join']
        joined=json.loads(joined_path.read_text())
        for key in ['mapping','quality_audit','score_archive']:assert ref(ROOT/joined[key]['path'])==joined[key]
        with (ROOT/summary['human_ratings_source']['path']).open(newline='',encoding='utf-8-sig') as stream:
            ratings={r['case_id']:r for r in csv.DictReader(stream)}
        quality={r['identity']['source_request_id']:r for r in map(json.loads,(ROOT/joined['quality_audit']['path']).read_text().splitlines())
                 if r['identity']['condition']=='instruct_paraphrase_v2b'}
        points=[]
        assert len(joined['rows'])==len(ratings)==20
        for row in joined['rows']:
            rating=ratings[row['case_id']]
            assert int(rating['fluency_1_to_5'])==row['fluency_1_to_5']
            assert rating['meaning_preservation']==row['meaning_preservation']
            q=quality[row['source_request_id']]
            assert q['payload']['edit']['token_dissimilarity']==row['token_dissimilarity']
            assert q['identity']['input_text_sha256']==row['original_text_sha256']
            assert q['identity']['text_sha256']==row['rewrite_text_sha256']
            for detector in ['hc3','radar']:
                clean_id='ai:'+row['source_request_id']+':clean'
                rewrite_id='ai:'+row['source_request_id']+':instruct_paraphrase_v2b'
                assert sources[clean_id]['text_sha256']==row['original_text_sha256']
                assert sources[rewrite_id]['text_sha256']==row['rewrite_text_sha256']
                before=scores[detector,clean_id]['score'];after=scores[detector,rewrite_id]['score']
                assert before==row[f'{detector}_clean_score'] and after==row[f'{detector}_v2b_score']
                points.append({'case_id':row['case_id'],'detector':detector,'generator':row['generator_key'],
                    'task_id':row['task_id'],'token_dissimilarity':row['token_dissimilarity'],
                    'human_fluency':row['fluency_1_to_5'],'meaning_preservation':row['meaning_preservation'],
                    'clean_score':before,'rewrite_score':after,'absolute_score_change':abs(after-before)})
        correlations={}
        for detector in ['hc3','radar']:
            subset=[r for r in points if r['detector']==detector]
            y=[r['absolute_score_change'] for r in subset]
            correlations[detector]={key:float(spearmanr([r[key] for r in subset],y).statistic)
                                    for key in ['token_dissimilarity','human_fluency']}
        versions={}
        for name in ['numpy','scipy','matplotlib','torch','transformers','datasets']:
            try:versions[name]=importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:versions[name]=None
        write('evidence.json',{'status':'completed','kind':'figure_refinement_bound_saved_evidence',
            'utc_timestamp':start.isoformat(),'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'dataset':'Frozen ASAP2 expanded study; no mixing with historical30 diagnostic rows',
            'split':'Cars held-out for forests/counts; both held-out tasks in the fixed20-case rated subset',
            'fig5_cells':fig5,'fig5_scope':{'source_generator':'mistral','task':'Car-Free Cities','per_class_n':60},
            'highlighted_maximum':maximum['selection']|{'case':maximum['chosen'],'difference':maximum['difference']},
            'fig6_transition_cells':transitions,'fig6_review_points':points,
            'human_fluency_counts':dict(Counter(r['fluency_1_to_5'] for r in joined['rows'])),
            'descriptive_spearman':correlations,
            'interpretation':'No claim of zero correlation, independence or causality; fluency is nearly constant (17/20 rated4). Direction is discarded only in requested absolute-change scatter.',
            'threshold':.5,'seed':0,'bootstrap_draws_source':4000,'models':registration['detectors'],
            'library_versions':versions,'source_library_versions':archive[0]['library_versions'],
            'inputs':[ref(p) for p in [archive_path,manifest_path,joined_path,REVIEW/'ratings.csv',
                       ROOT/joined['quality_audit']['path'],ROOT/'results/v3_expansion/batch4/batch4_statistics.json']],
            'no_model_inference':True,'wall_clock_seconds':time.perf_counter()-clock})
        import pandas as pd
        sys.path.insert(0,'/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
        from profile_data import profile_data,render_report
        frame=pd.DataFrame(points)[['detector','generator','token_dissimilarity','human_fluency','absolute_score_change']]
        for column in ['detector','generator']:frame[column]=frame[column].astype('category')
        frame.to_csv(OUT/'reviewed_points.csv',index=False)
        profile=profile_data(frame,group_cols=['detector'])
        (OUT/'reviewed_points_profile.md').write_text(render_report(profile)+'\n\nThere are 20 rated texts, repeated across two detector views, not 40 independent human ratings. Correlations are descriptive only.\n')
        print('Fig5: 12 condition/metric cells, 24 first/full estimates; maximum case included.')
        print('Fig6 counts:',[(r['detector'],r['generator'],r['condition'],r['lost'],r['recovered']) for r in transitions])
        print('Reviewed scatter: 20 cases per detector. Descriptive correlations:',correlations)
    except BaseException as error:
        write('evidence_failure.json',{'status':'failed','utc_timestamp':start.isoformat(),'error_type':type(error).__name__,'error':str(error)})
        raise


if __name__=='__main__':main()
