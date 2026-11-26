"""One focused truncation case, selected transparently from saved score cells."""
import argparse
from datetime import datetime, timezone
import hashlib
import html
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECORDS = ROOT/'results/figure_redesign/20261123_selected_v3'
PREVIOUS = ROOT/'paper/figure_refinement/20261123_selected_v2'
AUDIT = ROOT/'results/figure_redesign/20261123_selected_v2/first_fulltext_audit.json'
os.environ['MPLCONFIGDIR'] = str(RECORDS/'matplotlib_cache')
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'results/v3_expansion/batch4/scripts'))
sys.path.insert(0, str(ROOT/'paper/figure_refinement/20261123_selected_v1'))
from humanizer_bench.metrics import bootstrap_ci_diff, recall
from b4x_stats import proportion


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(path):
    return {'path':str(path.relative_to(ROOT)), 'sha256':sha(path)}


def gap(row):
    first, full = row['first_recall'], row['full_recall']
    return full['numerator']/full['denominator'] - first['numerator']/first['denominator']


def prepare():
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    source = json.loads(AUDIT.read_text())
    for item in source['inputs']:
        assert ref(ROOT/item['path']) == item
    groups = source['expanded']
    assert len(groups)==72
    assert {r['generator'] for r in groups}=={'qwen','mistral','gemma'}
    assert all(r['ai_n']==60 and r['human_n']==60 for r in groups)
    ranked = sorted(groups, key=lambda r:(-gap(r),r['task'],r['detector'],r['generator'],r['condition']))
    chosen = ranked[0]
    assert gap(chosen)==max(abs(gap(r)) for r in groups)
    assert sum(math.isclose(gap(r),gap(chosen),abs_tol=1e-15) for r in groups)==1
    manifest_path = ROOT/'results/v3_expansion/batch4/test1200_manifest.jsonl'
    archive_path = ROOT/'results/v3_expansion/batch4/execution/test_scores4800.jsonl'
    manifest = {r['sample_id']:r for r in map(json.loads,manifest_path.read_text().splitlines())}
    paired = []
    for line in archive_path.read_text().splitlines():
        row = json.loads(line)
        identity, payload = row['identity'], row['payload']
        original = manifest[identity['sample_id']]
        if identity['detector_key']!=chosen['detector'] or identity['task_id']!=chosen['task']:
            continue
        if original['label']==1 and (original['generator_key']!=chosen['generator'] or original['condition']!=chosen['condition']):
            continue
        chunks = payload['details']['chunks']
        text = ''.join(c['text'] for c in chunks)
        assert hashlib.sha256(text.encode()).hexdigest()==identity['text_sha256']==original['text_sha256']
        position=0
        for chunk in chunks:
            assert chunk['start']==position and chunk['end']-chunk['start']==len(chunk['text'])
            assert 0<chunk['tokens']<=512
            position=chunk['end']
        rebuilt=math.fsum((c['end']-c['start'])*c['score'] for c in chunks)/len(text)
        assert math.isclose(rebuilt,payload['score'],abs_tol=1e-12)
        paired.append({'sample_id':identity['sample_id'],'source_id':original['source_id'],
              'label':original['label'],'first_score':chunks[0]['score'],'full_score':payload['score'],
              'chunk_count':len(chunks),'text_sha256':identity['text_sha256']})
    assert len(paired)==120 and len({r['source_id'] for r in paired})==120
    paired.sort(key=lambda r:(r['label'],r['source_id']))
    ai=[r for r in paired if r['label']==1]
    humans=[r for r in paired if r['label']==0]
    assert len(ai)==len(humans)==60
    estimates={}
    for label, rows, metric in [('ai',ai,'recall'),('human',humans,'fpr')]:
        for strategy in ['first','full']:
            count=sum(r[f'{strategy}_score']>.5 for r in rows)
            expected=chosen[f'{strategy}_{metric}']
            assert count==expected['numerator'] and len(rows)==expected['denominator']
            estimates[f'{strategy}_{metric}']=proportion(count,len(rows))
    statistics=json.loads((ROOT/'results/v3_expansion/batch4/batch4_statistics.json').read_text())
    archived=next(r for r in statistics['cells'] if r['view']=='cars_full60' and r['generator']==chosen['generator']
        and r['detector']==chosen['detector'] and r['condition']==chosen['condition'] and r['working_point']=='default_0.5')
    assert estimates['full_recall']==archived['ai_recall']
    assert estimates['full_fpr']==archived['human_fpr']
    first=[int(r['first_score']>.5) for r in ai]
    full=[int(r['full_score']>.5) for r in ai]
    interval=bootstrap_ci_diff(recall,[1]*60,full,first,n_bootstrap=4000,seed=0)
    losses=sum(a and not b for a,b in zip(full,first))
    opposite=sum(b and not a for a,b in zip(full,first))
    assert losses==chosen['ai_first_negative_full_positive'] and opposite==chosen['ai_first_positive_full_negative']
    assert losses-opposite==sum(full)-sum(first)
    abstentions={s:sum(r[f'{s}_score']==.5 for r in paired) for s in ['first','full']}
    assert abstentions=={'first':0,'full':0}
    ranked_record=[{k:r[k] for k in ['task','detector','generator','condition','first_recall','full_recall']}
                   | {'full_minus_first':gap(r)} for r in ranked]
    gemma=max((r for r in groups if r['generator']=='gemma'),key=gap)
    versions={}
    for name in ['numpy','matplotlib','torch','transformers','datasets']:
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]=None
    result={'status':'completed','kind':'saved_score_posthoc_maximum_recall_case',
        'utc_timestamp':started.isoformat(),'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'selection':{'criterion':'largest full-text minus first-chunk AI recall at frozen score >0.5',
            'post_hoc':True,'candidate_cells':72,'pool':'2 tasks × 4 detectors × 3 source generators × 3 conditions',
            'ai_per_cell':60,'no_threshold_search':True,'metric_fixed_to_previous_fig5':'recall, not AUROC',
            'ties':'none; deterministic lexical tie break specified in code',
            'interpretation':'An observed maximum illustrating a possible effect, not an average effect or generator comparison'},
        'chosen':chosen,'ranked_cells':ranked_record,'largest_gemma_recall_case':gemma,
        'actual_corpus_size':{'human':60,'ai':60},'split':'Frozen expanded held-out Cars task; v2b outputs retained in full',
        'threshold':.5,'seed':0,'models':json.loads((ROOT/'results/v3_expansion/registrations/v3_batch4_registration.json').read_text())['detectors'],
        'estimates':estimates,'difference':{'direction':'full text minus first chunk','estimate':gap(chosen),
            'paired_bootstrap95':list(interval),'n_bootstrap':4000,'seed':0,
            'scope':'Pointwise conditional illustration; not multiplicity- or post-selection-adjusted'},
        'transitions':{'full_positive_first_negative':losses,'first_positive_full_negative':opposite},
        'abstention_counts':abstentions,'new_inference':False,'new_threshold_fit':False,
        'new_derived_statistics':'Wilson intervals for first-chunk rates and a paired recall-difference interval, computed from unchanged saved scores',
        'inputs':[ref(AUDIT),ref(manifest_path),ref(archive_path)],'library_versions':versions,
        'wall_clock_seconds':time.perf_counter()-clock}
    write(RECORDS/'case_analysis.json',result)
    write(RECORDS/'paired_scores.json',paired)
    # Profile the condition summaries, without treating cells as independent essays.
    import pandas as pd
    sys.path.insert(0,'/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
    from profile_data import profile_data,render_report
    frame=pd.DataFrame([{'task':r['task'],'detector':r['detector'],'generator':r['generator'],
                        'condition':r['condition'],'recall_change':gap(r)} for r in groups])
    for column in ['task','detector','generator','condition']:frame[column]=frame[column].astype('category')
    frame.to_csv(RECORDS/'candidate_cells.csv',index=False)
    profile=profile_data(frame,group_cols=['generator'])
    (RECORDS/'cell_profile.md').write_text(render_report(profile)+'\n\nRows are condition summaries, not resampling units. Every cell uses 60 AI essays. No cell-level bootstrap is used.\n')
    (HERE/'figure_intent.md').write_text('''# Focused Fig5

Show that first-chunk-only scoring can substantially reduce AI recall in an observed case.
Use the same fixed threshold as the earlier Fig5, not a threshold search. Rank the 72
balanced expanded cells by full-text minus first-chunk recall. Keep all 60 paired AI
texts in the selected cell. Gemma is included in the search. Do not compare generators
inside the figure. Display only two recall estimates and their pointwise Wilson intervals.
Report the dataset, detector, source generator, rewrite condition, human-FPR context,
abstention, and exploratory maximum-case selection in the caption.

The figure is a possibility example, not a typical-effect estimate, a detector benchmark,
a claim that only one generator is affected, or proof of uniform full-text superiority.
''')
    print('Selected',chosen['task'],chosen['detector'],chosen['generator'],chosen['condition'])
    print('Recall',estimates['first_recall'],estimates['full_recall'],'paired difference',result['difference'])
    print('Gemma maximum recall difference',gap(gemma),gemma['first_recall'],gemma['full_recall'])


def render():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    from matplotlib.text import Text
    from publication_style import apply_style,DETECTOR_COLORS,INK
    analysis=json.loads((RECORDS/'case_analysis.json').read_text())
    apply_style()
    fig,ax=plt.subplots(figsize=(3.5,1.85))
    fig.subplots_adjust(left=.26,right=.975,top=.90,bottom=.28)
    color=DETECTOR_COLORS[analysis['chosen']['detector']]
    records=[]
    for y,strategy,marker in [(1,'first','o'),(0,'full','s')]:
        metric=analysis['estimates'][f'{strategy}_recall']
        estimate=metric['estimate'];lo,hi=metric['wilson95']
        artist=ax.errorbar(estimate,y,xerr=[[estimate-lo],[hi-estimate]],marker=marker,
             markerfacecolor='white' if strategy=='first' else color,markeredgecolor=color,
             markeredgewidth=1.1,color=color,ms=5.5,lw=1.15,capsize=2.5,capthick=1.0,ls='none')
        assert list(artist.lines[0].get_xdata())==[estimate]
        segment=artist.lines[2][0].get_segments()[0]
        assert math.isclose(segment[0,0],lo,abs_tol=1e-15) and math.isclose(segment[1,0],hi,abs_tol=1e-15)
        ax.text(estimate,y+.19,f'{estimate:.1%}',ha='center',va='bottom',fontsize=9,fontweight='bold',color=INK)
        records.append({'strategy':strategy,**metric,'color':color,'marker':marker})
    ax.set(xlim=(-.035,1.035),ylim=(-.45,1.6),xticks=[0,.25,.5,.75,1],
           yticks=[1,0],yticklabels=['First chunk','Full text'],xlabel='AI recall')
    ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    ax.tick_params(direction='in',top=True,right=True,pad=5)
    ax.grid(False)
    assert all(s.get_visible() and s.get_linewidth()==1.1 for s in ax.spines.values())
    fig.canvas.draw();renderer=fig.canvas.get_renderer();texts=[]
    for text in fig.findobj(Text):
        if not(text.get_visible() and text.get_text()):continue
        assert text.get_fontsize()>=8
        box=text.get_window_extent(renderer)
        assert box.x0>=0 and box.y0>=0 and box.x1<=fig.bbox.x1 and box.y1<=fig.bbox.y1
        texts.append((text.get_text(),box))
    for i,(a,box) in enumerate(texts):
        for b,other in texts[i+1:]:
            common=box.intersection(box,other)
            assert common is None or common.width<=1 or common.height<=1,(a,b)
    sys.path.insert(0,'/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
    from visual_qa import audit_layout
    assert audit_layout(fig)==[]
    folder=HERE/'old_fig5';folder.mkdir(exist_ok=True)
    for extension in ['png','pdf','svg']:fig.savefig(folder/f'fig.{extension}',dpi=300,facecolor='white')
    from PIL import Image,ImageOps
    with Image.open(folder/'fig.png') as image:ImageOps.grayscale(image).save(folder/'grayscale.png',dpi=(300,300))
    plt.close(fig)
    write(RECORDS/'artist_audit.json',{'status':'passed','points':records,'text_overlaps':[],
          'clipped_text':[],'grid':False,'four_sided_frame_pt':1.1,'ticks':'in on all sides','font_min_pt':8,
          'size_inches':[3.5,1.85],'single_condition_only':True,'no_generator_comparison':True})


def package():
    import pymupdf
    from publication_style import FONTS
    a=json.loads((RECORDS/'case_analysis.json').read_text())
    delta=a['difference']['estimate']*100
    paired_low,paired_high=[100*v for v in a['difference']['paired_bootstrap95']]
    caption=(f'Truncation sensitivity in an observed maximum-recall-gap case (RADAR, Car-Free Cities, Mistral v2b; 60 paired AI texts; fixed strict score >0.5 threshold). '
        f'First chunk uses the first saved tokenizer window (at most 512 tokens, including special tokens). Full text is the character-weighted mean of all nonoverlapping chunk scores, without cross-chunk context. '
        f'Recall is 32/60 (53.3%) versus 49/60 (81.7%); first-chunk-only scoring misses 17 additional AI texts. '
        f'Error bars are pointwise Wilson 95% intervals. The full-minus-first difference is {delta:.1f} percentage points '
        f'(paired bootstrap 95% interval [{paired_low:.1f}, {paired_high:.1f}] points; 4,000 paired resamples, seed 0). '
        f'This case was selected post hoc for the largest recall gap among 72 task × detector × generator × condition cells, including Qwen, Mistral and Gemma. '
        f'Intervals are not selection-adjusted. Human FPR is 6/60 (10.0%) for first chunk and 10/60 (16.7%) for full text; abstention is 0/120 for both. '
        f'This illustrates a possible large truncation effect, not an average effect, generator comparison, or uniform superiority of full-text scoring.')
    (HERE/'fig5_caption.md').write_text(caption+'\n')
    normalized=RECORDS/'font_source.svg'
    normalized.write_text((HERE/'old_fig5/fig.svg').read_text().replace("font-family: 'Arimo'",'font-family: Arimo'))
    script=Path('/Users/zienzhu/.codex/skills/figgenie-paper-diagram/scripts/embed_fonts.py')
    result=subprocess.run([sys.executable,str(script),str(normalized),'-o',str(HERE/'old_fig5/fig.embedded.svg'),
                           '--font','arial','--no-cjk','--strict'],capture_output=True,text=True)
    (RECORDS/'font_embedding.log').write_text(result.stdout+result.stderr)
    assert result.returncode==0,result.stderr
    original=pymupdf.open(PREVIOUS/'selected_figures_review.pdf')
    new=pymupdf.open();new.insert_pdf(original,from_page=0,to_page=3)
    with pymupdf.open(HERE/'old_fig5/fig.pdf') as source:
        height=source[0].rect.height
        page=new.new_page(width=540,height=height+195)
        page.insert_font(fontname='Arimo',fontfile=str(FONTS/'Arimo-Regular.ttf'))
        page.insert_text((18,23),'Old Fig5 | Truncation impact: maximum-recall-gap case',fontname='Arimo',fontsize=11,color=(.13,.21,.28))
        page.show_pdf_page(pymupdf.Rect(18,43,522,43+height),source,0)
        assert page.insert_textbox(pymupdf.Rect(22,height+57,518,page.rect.height-12),caption,
                                  fontname='Arimo',fontsize=8.5,color=(.27,.33,.38))>=0
    new.insert_pdf(original,from_page=5,to_page=6)
    new.save(HERE/'selected_figures_review.pdf',garbage=4,deflate=True);new.close();original.close()
    source=(PREVIOUS/'review.html').read_text()
    for name in ['old_fig1','old_fig2','old_fig3','old_fig4','old_fig6','figA1']:
        source=source.replace(name+'/',f'../20261123_selected_v2/{name}/')
    source=source.replace('旧 Fig5 的单一生成器展示范围待确认，其余已按选择调整。',
        '旧 Fig5 已改为截断导致召回率降幅最大的单组案例，其余选定图件保持不变。')
    section=f'''<section id="old_fig5"><h2>旧 Fig5 · 截断影响案例</h2><p>同一批文本、同一阈值，只比较首个分块与全文。此组按最大召回率差异事后选取，不表示平均影响。</p><article><button class="preview" onclick="zoom('old_fig5/fig.png','旧 Fig5 · 截断影响案例')" aria-label="放大旧 Fig5"><img src="old_fig5/fig.png" alt="旧 Fig5 · 截断影响案例"></button><footer><a href="old_fig5/fig.pdf">矢量 PDF</a><a href="old_fig5/fig.embedded.svg">可编辑 SVG</a><a href="old_fig5/fig.png">PNG 原图</a></footer></article><details><summary>图注</summary><p>{html.escape(caption)}</p></details></section>'''
    source,count=re.subn(r'<section id="old_fig5">.*?</section>',lambda _:section,source,flags=re.S)
    assert count==1 and '待确认' not in source
    source=source.replace('旧 Fig5 A · 历史首段与全文判定','旧 Fig5 · 截断影响案例')
    (HERE/'review.html').write_text(source)
    captions=(PREVIOUS/'captions.md').read_text()
    captions,count=re.subn(r'## Old Fig5 A.*?(?=\n\n## Old Fig6)',
         lambda _:'## Old Fig5 | Truncation impact\n\n'+caption,captions,flags=re.S)
    assert count==1
    (HERE/'captions.md').write_text(captions)
    with pymupdf.open(HERE/'selected_figures_review.pdf') as revised, pymupdf.open(PREVIOUS/'selected_figures_review.pdf') as prior:
        assert len(revised)==7
        for index in [0,1,2,3,5,6]:
            assert revised[index].get_pixmap(dpi=72).samples==prior[index].get_pixmap(dpi=72).samples
        revised[4].get_pixmap(dpi=120).save(RECORDS/'fig5_caption_preview.png')
    with pymupdf.open(HERE/'old_fig5/fig.pdf') as doc:
        assert not doc[0].get_images() and all(font[2]!='Type3' for font in doc[0].get_fonts(full=True))
        assert all(doc.extract_font(font[0])[3] for font in doc[0].get_fonts(full=True))
    protected=json.loads((RECORDS/'protected_files_before.json').read_text())
    changes=[s for s,h in protected.items() if not(ROOT/s).is_file() or sha(ROOT/s)!=h]
    assert not changes,changes
    write(RECORDS/'manifest.json',{'status':'packaged_pending_visual_review','utc_timestamp':datetime.now(timezone.utc).isoformat(),
          'case_analysis':ref(RECORDS/'case_analysis.json'),'source_scores_unchanged':True,
          'selection_request':'Use the maximum-difference data group to illustrate possible large truncation impact, not a generator comparison',
          'previous_fig5_question':'resolved by user clarification; no longer limited to historical Qwen',
          'protected_files_checked':len(protected),'protected_file_changes':changes,
          'other_six_review_pages':'pixel-identical at 72dpi',
          'outputs':[ref(p) for p in sorted(HERE.rglob('*')) if p.is_file()]})
    print('Packaged focused Fig5 and updated seven-figure review; other six pages unchanged.')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true');args=parser.parse_args()
    start=datetime.now(timezone.utc)
    try:
        if args.prepare:prepare()
        else:render();package()
    except BaseException as error:
        write(RECORDS/f'failure_{start.strftime("%H%M%S%f")}.json',{'status':'failed','utc_timestamp':start.isoformat(),
             'error_type':type(error).__name__,'error':str(error)})
        raise
