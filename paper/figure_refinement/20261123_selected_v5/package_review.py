"""Assemble the selected review without rewriting any earlier artifact."""
from datetime import datetime,timezone
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import sys

import pymupdf
from PIL import Image
from pypdf import PdfReader

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RECORDS=ROOT/'results/figure_redesign/20261123_selected_v5'
PRIOR=ROOT/'paper/figure_refinement/20261123_selected_v4'
FONTS=Path('/Users/zienzhu/.agents/skill-repos/FigGenie-paper-diagram-skill/skills/figgenie-paper-diagram/assets/fonts')
CHANGED=['old_fig5','old_fig6','figA1']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    original_blocks=re.findall(r'## ([^\n]+)\n\n(.*?)(?=\n\n## |\Z)',(PRIOR/'captions.md').read_text(),flags=re.S)
    order=['old_fig1','old_fig2','old_fig3','old_fig4','old_fig5','old_fig6','figA1']
    assert len(original_blocks)==7
    captions={key:text.strip() for key,(_,text) in zip(order,original_blocks)}
    titles={key:title for key,(title,_) in zip(order,original_blocks)}
    titles.update({'old_fig5':'Old Fig5 | First chunk versus full text in context',
                   'old_fig6':'Old Fig6 | Bidirectional flips and score-change magnitude'})
    captions['old_fig5']=(
        'First-saved-chunk and character-weighted full-text decisions in the expanded Car-Free Cities cohort, '
        'holding the source generator fixed to Mistral. Each condition has 60 AI texts and the same 60 shared human references. '
        'Only Fast and RADAR are shown. Columns identify detectors; the first row reports human FPR and the remaining rows AI recall for Clean, Merge and v2b. '
        'Open circles use the first saved tokenizer chunk, and filled squares average all nonoverlapping chunk scores by character count. '
        'The default decision rule, score >0.5, is unchanged. Error bars are pointwise Wilson 95% intervals; abstention is 0/120 in every displayed strategy-condition cell. '
        'The shaded RADAR-v2b row retains the largest observed recall gap among the 72 expanded task-detector-generator-condition cells: '
        '32/60 (53.3%) versus 49/60 (81.7%), a full-minus-first difference of 28.3 percentage points '
        '(paired bootstrap 95% interval [16.7, 40.0] points; 4,000 paired resamples, seed 0). '
        'The other conditions and human-FPR rows supply context rather than a generator comparison. '
        'The maximum-case choice is post hoc and intervals are not selection-adjusted. This is not an average effect or a claim of uniform full-text superiority. '
        'The full-text adaptation does not restore cross-chunk context to the native detector. All points use expanded 60-per-source data, not the earlier historical 30-per-source instruction control.')
    captions['old_fig6']=(
        'Expanded-study diagnostics for HC3 and RADAR; historical and expanded results are not mixed. '
        'Left: Car-Free Cities clean-to-Merge/v2b decision transitions for Qwen and Mistral, 60 AI texts per cell, '
        'at the unchanged default decision rule, score >0.5. Lost is TP to FN, plotted above zero; Recovered is FN to TP, plotted below zero. '
        'Labels give nonnegative counts, and both detector rows use the same count scale. The four condition names are repeated below each detector row. '
        'For Mistral v2b, HC3 has 21 Lost and 1 Recovered, while RADAR has 9 Lost and 3 Recovered; net change therefore conceals bidirectional flips. '
        'These counts replace the historical 30-per-source analysis: the old instruction rewrite and the new v2b rewrite are different conditions, so their transition counts are not directly comparable. Right: the same fixed 20 human-reviewed v2b cases appear in each scatter column, covering both tasks and all three generators. '
        'The ordinate is absolute rewritten-minus-clean bounded detector score, not change in an authorship probability. '
        'Color and shape redundantly identify the source generator. Token dissimilarity is the archived whitespace-token edit measure; '
        'human fluency is the received 1-5 rating, not the semantic-preservation category. All scores, ratings and text identities are hash-joined. '
        'The two scatter columns within a detector share a y scale; HC3 and RADAR rows have different explicitly labeled scales for readability. '
        'No numeric jitter or fitted trend is used. Seventeen of 20 texts have fluency 4. These descriptive plots cannot establish zero correlation, '
        'independence or causality, and do not validate detector score change as a measure of semantic fidelity. '
        'The rated subset is not the same population as the left-hand four full-cohort cells; repeated views do not increase the number of rated texts.')
    # Captions for the two purely positional edits retain their scientific content.
    titles['figA1']='FigA1 | Cohort rows and detector columns'
    sys.dont_write_bytecode=True
    font_script=Path('/Users/zienzhu/.codex/skills/figgenie-paper-diagram/scripts/embed_fonts.py')
    logs=[]
    for key in CHANGED:
        source=RECORDS/f'{key}_font_source.svg'
        source.write_text((HERE/key/'fig.svg').read_text().replace("font-family: 'Arimo'",'font-family: Arimo'))
        run=subprocess.run([sys.executable,str(font_script),str(source),'-o',str(HERE/key/'fig.embedded.svg'),
                             '--font','arial','--no-cjk','--strict'],capture_output=True,text=True)
        logs.append(run.stdout+run.stderr);assert run.returncode==0,logs[-1]
    (RECORDS/'font_embedding.log').write_text('\n'.join(logs))
    with pymupdf.open(PRIOR/'selected_figures_review.pdf') as previous:
        revised=pymupdf.open()
        for index,key in enumerate(order):
            if key not in CHANGED:revised.insert_pdf(previous,from_page=index,to_page=index);continue
            with pymupdf.open(HERE/key/'fig.pdf') as source:
                height=source[0].rect.height
                page=revised.new_page(width=540,height=height+230)
                page.insert_font(fontname='Arimo',fontfile=str(FONTS/'Arimo-Regular.ttf'))
                page.insert_text((18,23),titles[key],fontname='Arimo',fontsize=11,color=(.13,.21,.28))
                page.show_pdf_page(pymupdf.Rect(18,43,522,43+height),source,0)
                assert page.insert_textbox(pymupdf.Rect(22,height+57,518,page.rect.height-12),captions[key],
                     fontname='Arimo',fontsize=8.5,color=(.27,.33,.38))>=0,key
        revised.save(HERE/'selected_figures_review.pdf',garbage=4,deflate=True);revised.close()
    source=(PRIOR/'review.html').read_text()
    metadata={
        'old_fig4':('旧 Fig4 B · 分数与三种阈值','图例下移，分数散点、阈值和坐标保持不变。'),
        'old_fig5':('旧 Fig5 A · 首段与全文策略','只保留 Fast 和 RADAR，点估计、区间及最大差异标注不变。'),
        'old_fig6':('旧 Fig6 · 抵消与分数变化','每行分别标组名，右侧四面板收紧；左栏为扩展实验每组 60 篇，不与历史 30 篇旧改写混用。'),
        'figA1':('FigA1 · 嵌套样本对照','底部检测器名称上移，纵轴标题右移，贴近面板。')}
    for key,(label,change) in metadata.items():
        section=f'''<section id="{key}"><h2>{label}</h2><p>{change}</p><article><button class="preview" onclick="zoom('{key}/fig.png','{label}')" aria-label="放大 {label}"><img src="{key}/fig.png" alt="{label}"></button><footer><a href="{key}/fig.pdf">矢量 PDF</a><a href="{key}/fig.embedded.svg">可编辑 SVG</a><a href="{key}/fig.png">PNG 原图</a></footer></article><details><summary>图注</summary><p>{html.escape(captions[key])}</p></details></section>'''
        source,count=re.subn(r'<section id="'+key+r'">.*?</section>',lambda _:section,source,flags=re.S)
        assert count==1,key
    source,count=re.subn(r'(<header>.*?<p>).*?</p>',
         lambda m:m.group(1)+'本轮更新旧 Fig5、Fig6 与 FigA1。其余图、原始数据和旧稿保持不变。图内只保留必要标签，详细范围与限制见图注。</p>',source,count=1,flags=re.S)
    assert count==1
    (HERE/'review.html').write_text(source)
    (HERE/'captions.md').write_text('# Figure captions\n\n'+'\n\n'.join('## '+titles[k]+'\n\n'+captions[k] for k in order)+'\n')
    write(RECORDS/'captions.json',{k:{'title':titles[k],'caption':captions[k]} for k in order})
    vector=[]
    for key in CHANGED:
        with pymupdf.open(HERE/key/'fig.pdf') as doc:
            assert not doc[0].get_images() and all(f[2]!='Type3' for f in doc[0].get_fonts(full=True))
        for fontref in PdfReader(HERE/key/'fig.pdf').pages[0]['/Resources']['/Font'].values():
            font=fontref.get_object()
            for descendant in font.get('/DescendantFonts',[font]):
                desc=descendant.get_object()['/FontDescriptor'].get_object()
                assert any(k in desc for k in ['/FontFile','/FontFile2','/FontFile3'])
        with Image.open(HERE/key/'fig.png') as image:assert image.width==2100 and round(image.info['dpi'][0])==300
        vector.append({'figure':key,'raster_images':0,'fonts_embedded':True})
    with pymupdf.open(HERE/'selected_figures_review.pdf') as new,pymupdf.open(PRIOR/'selected_figures_review.pdf') as old:
        assert len(new)==7
        for index in [0,1,2,3]:assert new[index].get_pixmap(dpi=72).samples==old[index].get_pixmap(dpi=72).samples
        for index in range(4,7):new[index].get_pixmap(dpi=100).save(RECORDS/f'review_page_{index+1}.png')
    protected=json.loads((RECORDS/'protected_files_before.json').read_text())
    changes=[p for p,h in protected.items() if not(ROOT/p).is_file() or sha(ROOT/p)!=h]
    assert not changes,changes
    write(RECORDS/'manifest.json',{'status':'packaged_pending_final_visual_review','utc_timestamp':datetime.now(timezone.utc).isoformat(),
        'data_source':{'path':'results/figure_redesign/20261123_selected_v5/evidence.json','sha256':sha(RECORDS/'evidence.json')},
        'original_files_checked':len(protected),'original_file_changes':changes,'vector_exports':vector,
        'unchanged_review_pages':[1,2,3,4],'outputs':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in sorted(HERE.rglob('*')) if p.is_file()]})
    print('Packaged four revised figures and seven-page review. Original files unchanged:',len(protected))


if __name__=='__main__':main()
