"""Refine selected Fig1 A and old Fig2 C without touching their sources."""
from datetime import datetime, timezone
import hashlib
import html
import json
import math
import os
from pathlib import Path
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
RECORDS = ROOT/'results/figure_redesign/20261123_selected_v1'
SOURCE = ROOT/'results/v3_expansion/batch4/batch4_statistics.json'
EXPECTED_SOURCE = '7e761089f9b93dfca64ef235a43dc502e699310dccabc637ffc069bfd7c6ede9'
os.environ.setdefault('MPLCONFIGDIR', str(RECORDS/'matplotlib-cache'))

import matplotlib
matplotlib.use('Agg')
from matplotlib import colors as mpl_colors
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

from publication_style import (INK, MUTED, DETECTOR_COLORS, DETECTOR_LABELS,
                               POINTS, POINT_LABELS, MARKERS, ORIGIN_COLORS,
                               EVIDENCE, apply_style, palette_record)

CAPTION_FIG1 = '''Architecture and evidence flow in humanizer-bench. Frozen task preparation and actual responses supply the Dataset interface. Attack computes AI transformations once and shares the same variants across detector backends; human controls and clean AI inputs bypass transformation. The four colored detector tiles illustrate the essay application's Fast surrogate, HC3, RADAR and Desklib adapters, not a fixed set required by the core. The optional full-document adapter retains character spans and chunk-level evidence. Companion instrumentation incrementally records text, variants, hashes, chunks, scores and completion status. Failed or partial runs remain incomplete. Offline replay and study analysis read the hash-checked archive without new generation, rewriting or detector inference. Dashed connections supply development-frozen thresholds and separately joined quality records only to the study analysis. Core strict-threshold decisions and the companion calibrated sentinel-exclusion rule remain distinct. Quality joins do not certify fidelity or automatically filter examples. Icons are schematic, not experimental measurements.'''

CAPTION_FIG2 = '''Observed operating points after paragraph-level v2b rewriting. Columns identify detectors and rows identify held-out writing tasks. Circles use the default 0.5 threshold, open squares use the strict development-derived threshold, and triangles use the FPR05 development-derived threshold. Strict and FPR05 produce zero and three empirical exceedances among 60 development humans, respectively; they do not imply identical held-out FPR. All 24 archived operating points and their 48 marginal Wilson 95% intervals are retained. Each task has 60 shared human references and 180 rewritten AI texts pooled across the three generator families. Operational abstention is 0/240 at every displayed point. The points are discrete operating settings, not a fitted ROC curve; intervals are marginal, not joint confidence regions. All retained rewrites remain included, including outputs with quality limitations, and lower detection is not treated as fidelity-qualified evasion. Sources E8 and E13.'''


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2)+'\n')


class Architecture:
    """Editable native SVG, with schematic symbols kept inside their nodes."""
    def __init__(self):
        self.parts = []
        self.nodes = []
        self.edges = []

    def text(self, x, y, label, size=9, weight=400, color=INK, anchor='start'):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{html.escape(label)}</text>')

    def rect(self, x, y, width, height, fill='white', stroke='#AFBEC9', radius=4, weight=.8):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')

    def path(self, value, color=INK, width=1, fill='none'):
        self.parts.append(f'<path d="{value}" fill="{fill}" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')

    def circle(self, cx, cy, radius, fill='white', stroke=INK, width=1):
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def page(self, x, y, width=23, height=28, color=INK, altered=False):
        self.path(f'M{x},{y} H{x+width-6} L{x+width},{y+6} V{y+height} H{x} Z',color,.9,'#FFFFFF')
        self.path(f'M{x+width-6},{y} V{y+6} H{x+width}',color,.8)
        lengths = [width-8,width-11,width-7] if altered else [width-7,width-7,width-12]
        for i,length in enumerate(lengths):
            self.path(f'M{x+4},{y+11+i*5} h{length}',color,1.4 if altered and i==1 else .8)

    def arrow(self, id, source, target, points, control=False, evidence=False):
        color = MUTED if control else EVIDENCE if evidence else INK
        self.edges.append({'id':id,'from':source,'to':target,'kind':'control' if control else 'data','route':'orthogonal'})
        path='M '+' L '.join(f'{x},{y}' for x,y in points)
        dash=' stroke-dasharray="4 3"' if control else ''
        marker='arrow-control' if control else 'arrow-evidence' if evidence else 'arrow-main'
        self.parts.append(f'<g id="e:{id}" data-from="{source}" data-to="{target}"><path d="{path}" fill="none" stroke="{color}" stroke-width="{.9 if control else 1.05}"{dash} marker-end="url(#{marker})"/></g>')

    def node(self, id, x, y, w, h, labels, parent=None, evidence=False):
        item={'id':id,'label':' '.join(labels),'kind':'store' if id=='archive' else 'module','role':'existing'}
        if parent:item['parent']=parent
        self.nodes.append(item)
        self.parts.append(f'<g id="n:{id}" data-kind="node">')
        self.rect(x,y,w,h,'#EAF5F3' if evidence else 'white',EVIDENCE if evidence else '#91A6B5',weight=.9)

    def end(self):
        self.parts.append('</g>')

    def draw(self):
        self.node('prepared',18,12,220,44,['Frozen inputs'])
        self.page(31,22,20,25,color=MUTED)
        self.path('M28,24 V50 H46',MUTED,.9)
        self.text(67,39,'Frozen inputs',10,700)
        self.end()

        self.node('settings',286,12,200,44,['Frozen thresholds','Quality records'])
        for yy,cx in [(25,309),(32,317),(40,307)]:
            self.path(f'M300,{yy} H324',MUTED,.9)
            self.circle(cx,yy,2.3,'white',MUTED,.85)
        self.text(339,31,'Frozen thresholds',9,700)
        self.text(339,45,'Quality records',8)
        self.end()

        self.parts.append('<g id="c:core">')
        self.rect(12,76,480,140,'#F3F7FA','#CAD7E0',radius=5,weight=.7)
        self.text(24,93,'Evaluation core',9,700)
        self.end()

        self.node('dataset',18,103,102,81,['Dataset','Human','AI'],parent='core')
        self.text(69,119,'Dataset',9,700,anchor='middle')
        self.page(35,130,22,28,color=ORIGIN_COLORS['human'])
        self.page(80,130,22,28,color=ORIGIN_COLORS['ai'])
        self.text(46,174,'Human',8,color=ORIGIN_COLORS['human'],anchor='middle')
        self.text(91,174,'AI',8,color=ORIGIN_COLORS['ai'],anchor='middle')
        self.end()

        self.node('attack',140,103,102,81,['Attack','Shared AI variants'],parent='core')
        self.text(191,119,'Attack',9,700,anchor='middle')
        self.page(152,132,21,27,color=ORIGIN_COLORS['ai'])
        self.page(209,128,21,27,color=ORIGIN_COLORS['ai'],altered=True)
        self.path('M177,145 H201 M197,141 L201,145 L197,149',ORIGIN_COLORS['ai'],1.1)
        self.path('M205,131 V159 H225',ORIGIN_COLORS['ai'],.8)
        self.text(191,174,'Shared AI variants',8,anchor='middle')
        self.end()

        self.node('detector',262,103,102,81,['Detectors','Fast','HC3','RADAR','Desklib'],parent='core')
        self.text(313,119,'Detectors',9,700,anchor='middle')
        for i,(key,label) in enumerate(DETECTOR_LABELS.items()):
            x=271+(i%2)*45; y=132+(i//2)*24
            rgb=mpl_colors.to_rgb(DETECTOR_COLORS[key])
            pale=mpl_colors.to_hex(tuple(.91+.09*v for v in rgb))
            self.rect(x,y,39,17,pale,DETECTOR_COLORS[key],radius=2,weight=.8)
            self.text(x+19.5,y+11.5,label,8,700,DETECTOR_COLORS[key],'middle')
        self.end()

        self.node('metrics',384,103,102,81,['Metrics','Rates + ranking'],parent='core')
        self.text(435,119,'Metrics',9,700,anchor='middle')
        self.path('M411,133 V160 H461',INK,1.05)
        for x,y in [(422,147),(438,140),(454,134)]:
            self.path(f'M{x},{y-5} V{y+5} M{x-3},{y-5} H{x+3} M{x-3},{y+5} H{x+3}',MUTED,.85)
            self.circle(x,y,2.1,EVIDENCE,EVIDENCE,.8)
        self.text(435,174,'Rates + ranking',8,anchor='middle')
        self.end()

        self.node('archive',18,249,220,60,['Evidence archive','Text · chunks · scores'],evidence=True)
        self.path('M34,270 V291 C34,299 65,299 65,291 V270',EVIDENCE,1.1,'#F7FCFB')
        self.parts.append(f'<ellipse cx="49.5" cy="270" rx="15.5" ry="5" fill="#D6ECE8" stroke="{EVIDENCE}" stroke-width="1.1"/>')
        self.path('M34,281 C34,289 65,289 65,281',EVIDENCE,.9)
        self.text(82,273,'Evidence archive',10,700,color=EVIDENCE)
        self.text(82,291,'Text · chunks · scores',8)
        self.end()

        self.node('analysis',286,249,200,60,['Offline replay','Study analysis'],evidence=True)
        self.page(306,271,16,21,color=EVIDENCE)
        self.path('M303,293 C292,283 298,266 310,265 C318,263 325,266 328,273 M323,272 L328,273 L328,268',EVIDENCE,1.2)
        self.text(339,273,'Offline replay',10,700,color=EVIDENCE)
        self.text(339,291,'Study analysis',8)
        self.end()

        self.arrow('prepared-dataset','prepared','dataset',[(18,34),(6,34),(6,143.5),(18,143.5)])
        for id,a,b,x in [('variants','dataset','attack',120),('scoring','attack','detector',242),('summaries','detector','metrics',364)]:
            self.arrow(id,a,b,[(x,143.5),(x+20,143.5)])
        self.arrow('clean-bypass','dataset','detector',[(69,184),(69,204),(313,204),(313,184)])
        self.text(191,199,'Human + clean AI',8,anchor='middle')
        self.arrow('recording','core','archive',[(492,160),(497,160),(497,232),(128,232),(128,249)],evidence=True)
        self.arrow('replay','archive','analysis',[(238,279),(286,279)],evidence=True)
        self.arrow('settings-analysis','settings','analysis',[(486,34),(501,34),(501,279),(486,279)],control=True)

        definitions=''.join(f'<marker id="arrow-{key}" markerWidth="5" markerHeight="5" refX="4.5" refY="2.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L5,2.5 L0,5 Z" fill="{color}"/></marker>' for key,color in [('main',INK),('control',MUTED),('evidence',EVIDENCE)])
        svg='<svg xmlns="http://www.w3.org/2000/svg" width="504pt" height="320pt" viewBox="0 0 504 320" style="font-family:Arimo, Arial, sans-serif"><defs>'+definitions+'</defs><rect width="504" height="320" fill="white"/>'+''.join(self.parts)+'</svg>'
        folder=OUT/'fig1';folder.mkdir(exist_ok=True)
        (folder/'fig.svg').write_text(svg)
        spec={'meta':{'id':'humanizer-fig1-selected','title':'Auditable evaluation and evidence replay','figure_kind':'whole-system','kind':'architecture','column':'double','template':'pipeline','palette':'custom','font':'arial','caption_draft':CAPTION_FIG1,'notes':'User selected A. Retain its topology; replace explanatory small text with original vector symbols and move qualifications to the caption.'},
              'containers':[{'id':'core','label':'Evaluation core','kind':'band','role':'boundary'}],
              'nodes':self.nodes,'edges':self.edges,
              'style_overrides':{'palette_roles':{'module':'#FFFFFF','stroke':'#91A6B5','text':INK,'accent':'#EAF5F3','arrow':INK}},
              'notes':'Colored detector tiles use the same identities as the quantitative figure. Node icons are schematic. No new model, stage, automatic quality filter, or training loop is introduced. Companion recording is deliberately connected to the evaluation boundary, not represented as a storage guarantee of the core.'}
        write_json(folder/'spec.json',spec)
        old_brief=ROOT/'paper/figure_candidates/20261123_round1/fig1_A/brief.md'
        (folder/'brief.md').write_text(old_brief.read_text()+'\n## Selected refinement\n\nUser selected A and requested consistent group colors, essential labels only, and richer semantic graphics. Original SVG icons now show frozen documents, human/AI inputs, shared variants, four illustrative detector backends, metric summaries, an evidence store and offline replay. Diagram qualifications are in captions.md. The selected topology and core/companion boundary remain unchanged.\n')
        (folder/'plan.md').write_text('# Fig1 A refinement\n\n504 × 320 pt. Arimo throughout. Essential text is 8–10 pt. All explanatory footer text moves to the caption. Colored detector tiles must exactly match the quantitative figure. Original editable vector icons are drawn as part of each node, not as remote or raster art. Solid data arrows and a dashed frozen-settings arrow preserve the selected topology. Check labels, icon containment, arrow crossings, hash/archive semantics and native vector/font export.\n')


def quantitative(rows):
    apply_style()
    cells={(row['view'],row['detector'],row['working_point']):row for row in rows}
    tasks=[('cars_full60','Car-Free Cities'),('venus_full60','Exploring Venus')]
    fig,axes=plt.subplots(2,4,figsize=(7,4.25),sharex=True,sharey=True)
    fig.subplots_adjust(left=.095,right=.985,top=.80,bottom=.12,hspace=.46,wspace=.20)
    artist_records=[]
    for i,(view,title) in enumerate(tasks):
        for j,(key,color) in enumerate(DETECTOR_COLORS.items()):
            ax=axes[i,j]
            for index,point in enumerate(POINTS):
                row=cells[view,key,point]
                fpr,recall=row['human_fpr'],row['ai_recall']
                x,y=fpr['estimate'],recall['estimate']
                container=ax.errorbar(x,y,
                    xerr=[[x-fpr['wilson95'][0]],[fpr['wilson95'][1]-x]],
                    yerr=[[y-recall['wilson95'][0]],[recall['wilson95'][1]-y]],
                    color=color,marker=MARKERS[index],ms=5,
                    markerfacecolor='white' if index==1 else color,
                    markeredgewidth=1,lw=1,capsize=2.4,capthick=.95,zorder=3+index)
                actual_x,actual_y=container.lines[0].get_data()
                assert actual_x[0]==x and actual_y[0]==y
                assert mpl_colors.to_hex(container.lines[0].get_markeredgecolor())==color.lower()
                horizontal=container.lines[2][0].get_segments()[0]
                vertical=container.lines[2][1].get_segments()[0]
                for observed,expected in zip([horizontal[0][0],horizontal[1][0],vertical[0][1],vertical[1][1]],fpr['wilson95']+recall['wilson95']):
                    assert math.isclose(float(observed),expected,rel_tol=0,abs_tol=1e-15)
                artist_records.append({'view':view,'detector':key,'working_point':point,
                    'estimate_xy':[x,y],'wilson_fpr':fpr['wilson95'],'wilson_recall':recall['wilson95'],
                    'color':color,'marker':MARKERS[index]})
            # Padding changes the viewport only, keeping 0% and 100% markers
            # clear of the heavier spines without moving their coordinates.
            ax.set_xlim(-.025,.45);ax.set_ylim(-.04,1.06)
            ax.set_xticks([0,.2,.4]);ax.set_yticks([0,.5,1])
            ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
            ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
            ax.grid(False,which='both',axis='both')
            ax.tick_params(which='major',direction='in',top=True,right=True,bottom=True,left=True,length=3.2,width=.95,pad=4)
            for spine in ax.spines.values():spine.set_visible(True);spine.set_linewidth(1.1)
            if i==0:ax.set_title(DETECTOR_LABELS[key],color=color,fontweight='bold',pad=9)
            assert all(spine.get_visible() and spine.get_linewidth()==1.1 for spine in ax.spines.values())
            assert not any(line.get_visible() for line in ax.get_xgridlines()+ax.get_ygridlines())
            assert ax.xaxis.get_tick_params()['direction']=='in' and ax.yaxis.get_tick_params()['direction']=='in'
        heading=.935 if i==0 else axes[i,0].get_position().y1+.044
        fig.text(.095,heading,f'({chr(97+i)})  {title}',fontsize=9,fontweight='bold')
    handles=[Line2D([],[],color=INK,marker=marker,markerfacecolor='white' if i==1 else INK,markeredgewidth=1,lw=0,label=label,ms=5)
             for i,(marker,label) in enumerate(zip(MARKERS,POINT_LABELS))]
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.995,.985),ncol=3,frameon=False,handletextpad=.45,columnspacing=1.1)
    fig.supxlabel('Human false-positive rate',y=.015,fontsize=9)
    fig.supylabel('AI recall after v2b rewriting',x=.005,fontsize=9)
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    for ax in axes.flat:
        safe_box=ax.get_window_extent(renderer).padded(-fig.dpi/72)
        for line in ax.lines:
            box=line.get_window_extent(renderer)
            assert (box.x0>=safe_box.x0 and box.x1<=safe_box.x1 and
                    box.y0>=safe_box.y0 and box.y1<=safe_box.y1), 'A marker or interval cap is too close to the four-sided frame.'
    folder=OUT/'old_fig2';folder.mkdir(exist_ok=True)
    for suffix in ['svg','pdf','png']:
        fig.savefig(folder/f'fig.{suffix}',facecolor='white')
    assert len(fig.texts)==4, 'Only two task headings and two shared axis labels belong outside the axes.'
    write_json(RECORDS/'artist_data_audit.json',{'status':'passed','points':artist_records,'point_count':len(artist_records),'interval_count':2*len(artist_records),'coordinate_jitter':False,'all_eight_axes':{'grid':False,'ticks':'in','top_right_ticks':True,'four_spines':True,'spine_width_pt':1.1},'figure_level_text':[item.get_text() for item in fig.texts]})
    import sys
    sys.path.insert(0,'/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
    from visual_qa import audit_layout
    write_json(folder/'layout-audit.json',audit_layout(fig))
    plt.close(fig)


def main():
    start=time.perf_counter()
    raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED_SOURCE
    data=json.loads(raw)
    rows=[row for row in data['cells'] if row['view'] in ['cars_full60','venus_full60'] and row['generator']=='pooled' and row['condition']=='instruct_paraphrase_v2b' and row['working_point'] in POINTS]
    assert len(rows)==24
    for row in rows:
        assert row['human_fpr']['denominator']==60 and row['ai_recall']['denominator']==180
        assert row['abstention_rate']['numerator']==0 and row['abstention_rate']['denominator']==240
        assert row['human_fpr']['wilson95'][1]<.45
    write_json(OUT/'palette.json',palette_record())
    Architecture().draw()
    quantitative(rows)
    (OUT/'captions.md').write_text('# Figure captions\n\n## Fig1\n\n'+CAPTION_FIG1+'\n\n## Old Fig2 — final numbering pending\n\n'+CAPTION_FIG2+'\n')
    write_json(RECORDS/'plotted_cells.json',rows)
    write_json(RECORDS/'generation_status.json',{'kind':'selected_figure_refinement','status':'drawn; browser checks pending','utc_timestamp':datetime.now(timezone.utc).isoformat(),'source_sha256':EXPECTED_SOURCE,'seed':data['seed'],'detectors':list(DETECTOR_COLORS),'attack':'saved instruct_paraphrase_v2b','dataset':data['dataset'],'split':data['split'],'actual_corpus_size_per_task':240,'thresholds':'unchanged; exact values retained in plotted_cells.json','wall_clock_seconds':round(time.perf_counter()-start,3),'no_new_model_inference':True})
    print('Selected Fig1 A and old Fig2 C refined. All 24 plotted points and all 48 Wilson intervals audited against source statistics.')


if __name__=='__main__':main()
