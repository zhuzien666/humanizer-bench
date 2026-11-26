"""Six offline layout candidates, isolated from the manuscript and source data.

Run with the shared figure environment. Architecture rendering/checking is a
separate explicit step because it launches Chromium. No model is loaded.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RECORDS = ROOT / 'results/figure_redesign/20261123_round1'
SOURCE = ROOT / 'results/v3_expansion/batch4/batch4_statistics.json'
SOURCE_SHA = '7e761089f9b93dfca64ef235a43dc502e699310dccabc637ffc069bfd7c6ede9'
os.environ.setdefault('MPLCONFIGDIR', str(RECORDS / 'matplotlib-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

INK = '#213547'
MUTED = '#647586'
TEAL = '#177F7D'
BLUE = '#356C9A'
COLORS = {'fast': '#26739B', 'hc3': '#D07422', 'radar': '#368663', 'desklib': '#9457A4'}
LABELS = {'fast': 'Fast', 'hc3': 'HC3', 'radar': 'RADAR', 'desklib': 'Desklib'}
POINTS = ('default_0.5', 'cal_fpr_strict', 'cal_fpr05')
POINT_LABELS = ('Default', 'Strict', 'FPR05')
MARKERS = ('o', 's', '^')
TASKS = [('cars_full60', 'Car-Free Cities'), ('venus_full60', 'Exploring Venus')]


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + '\n')


class Diagram:
    def __init__(self, variant, height, template):
        self.variant = variant
        self.height = height
        self.elements = []
        self.nodes = []
        self.edges = []
        self.containers = []
        self.spec = {'meta': {'id': 'humanizer-fig1-' + variant.lower(),
                             'title': 'Auditable evaluation and evidence replay',
                             'figure_kind': 'whole-system', 'kind': 'architecture',
                             'column': 'double', 'template': template,
                             'palette': 'custom', 'font': 'helvetica',
                             'caption_draft': 'Frozen preparation, four replaceable evaluation interfaces, and companion evidence handling. Shared AI variants and unchanged reference inputs feed the evaluation. Hash-checked replay uses saved text/chunk/score evidence, development-frozen thresholds and separate quality records without new model inference.',
                             'notes': 'JOSS-oriented software figure. Not an AI-model anatomy diagram. User approved the three layout briefs in the preceding plan.'},
                     'nodes': self.nodes, 'edges': self.edges, 'containers': self.containers,
                     'style_overrides': {'palette_roles': {'module':'#FFFFFF','stroke':'#A8B8C5','text':INK,'text-muted':MUTED,'accent':'#EAF5F3','arrow':BLUE,'container':'#F6F8FA'}},
                     'notes': 'Core and companion workflow are distinct. Dashed arrows carry only frozen study settings. Offline analysis uses saved evidence, not model inference. Neutral-sentinel exclusion at nondefault thresholds belongs to the study analysis.'}

    def text(self, x, y, value, size=7.5, weight=400, color=INK, anchor='start'):
        self.elements.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{html.escape(value)}</text>')

    def container(self, id, x, y, w, h, label, title_x=None):
        self.containers.append({'id': id, 'label': label, 'kind': 'band', 'role': 'boundary'})
        self.elements.append(f'<g id="c:{id}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="#F6F8FA" stroke="#D8E1E8" stroke-width="0.5"/>')
        self.text(title_x or x + 12, y + 18, label, 7, 700, MUTED)
        self.elements.append('</g>')

    def node(self, id, x, y, w, h, title, lines, accent=False, parent=None):
        label = ' '.join([title, *lines])
        record = {'id': id, 'label': label, 'kind': 'store' if id == 'archive' else 'module',
                  'role': 'existing', 'notes': 'Implemented project component, not a claim of first-of-kind novelty.'}
        if parent:
            record['parent'] = parent
        self.nodes.append(record)
        fill, border = ('#EAF5F3', TEAL) if accent else ('#FFFFFF', '#A8B8C5')
        self.elements.append(f'<g id="n:{id}" data-kind="node"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{border}" stroke-width="0.65"/>')
        line_count = len(lines)
        total_height = 9 + line_count * 9
        baseline = y + (h - total_height) / 2 + 7
        self.text(x + w/2, baseline, title, 8, 700, TEAL if accent else INK, 'middle')
        for i, line in enumerate(lines):
            self.text(x + w/2, baseline + 11 + i*9, line, 6.8, 400, MUTED, 'middle')
        self.elements.append('</g>')

    def edge(self, id, source, target, points, dashed=False, notes=''):
        self.edges.append({'id': id, 'from': source, 'to': target,
                           'kind': 'control' if dashed else 'data',
                           'route': 'orthogonal', 'notes': notes})
        path = 'M ' + ' L '.join(f'{x},{y}' for x, y in points)
        style = ' stroke-dasharray="3 2"' if dashed else ''
        self.elements.append(f'<g id="e:{id}" data-from="{source}" data-to="{target}"><path d="{path}" fill="none" stroke="{MUTED if dashed else BLUE}" stroke-width="0.75"{style} marker-end="url(#arrow)"/></g>')

    def common_top(self):
        self.node('prepared', 18, 22, 220, 43, 'Task + actual outputs',
                  ['requests, model settings and raw responses frozen'])
        self.node('settings', 286, 22, 200, 43, 'Study settings',
                  ['development-frozen thresholds + quality records'])

    def core_row(self, y, parent):
        self.node('dataset', 18, y, 102, 45, 'Dataset', ['text · label · source', 'frozen identities'], parent=parent)
        self.node('attack', 140, y, 102, 45, 'Attack', ['AI only; rewrite once', 'share the exact variants'], parent=parent)
        self.node('detector', 262, y, 102, 45, 'Detector', ['optional full-text adapter', 'retains chunk evidence'], parent=parent)
        self.node('metrics', 384, y, 102, 45, 'Metrics', ['strict core decisions', 'rates · ranking · paired CIs'], parent=parent)
        for id, a, b, x in [('variants','dataset','attack',120), ('scoring','attack','detector',242), ('summary','detector','metrics',364)]:
            self.edge(id, a, b, [(x,y+22.5),(x+20,y+22.5)])
        self.edge('humans-bypass', 'dataset', 'detector', [(69,y+45),(69,y+70),(313,y+70),(313,y+45)],
                  notes='Human references bypass transformation; original AI text is also retained as the clean condition.')
        self.text(191, y+65, 'Human + clean AI pass unchanged', 6.8, color=MUTED, anchor='middle')

    def save(self):
        directory = OUT / ('fig1_' + self.variant)
        directory.mkdir(exist_ok=True)
        prefix = '<svg xmlns="http://www.w3.org/2000/svg" width="504pt" height="%spt" viewBox="0 0 504 %s" style="font-family:\'TeX Gyre Heros\', Helvetica, Arial, sans-serif"><defs><marker id="arrow" markerWidth="5" markerHeight="5" refX="4.5" refY="2.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L5,2.5 L0,5 Z" fill="%s"/></marker></defs><rect width="504" height="%s" fill="white"/>' % (self.height,self.height,BLUE,self.height)
        (directory/'fig.svg').write_text(prefix + ''.join(self.elements) + '</svg>')
        write_json(directory/'spec.json', self.spec)
        (directory/'brief.md').write_text(COMMON_BRIEF + '\n\n## Candidate layout\n\n' + DESCRIPTIONS[self.variant] + '\n')
        (directory/'plan.md').write_text(f'# Fig1 {self.variant}: drawing plan\n\nCanvas 504 × {self.height} pt. Helvetica-compatible open TeX Gyre Heros. Core interfaces use a grey boundary; the archive/replay path uses teal. Solid arrows show data; dashed arrows carry study settings.\n\n' + DESCRIPTIONS[self.variant] + '\n\nChecks: every label ≥6.8 pt; no cropped text; human bypass retained; only study analysis consumes development thresholds; no feedback from held-out results; offline replay reads the evidence archive; failure completeness remains explicit.\n\nReferences inspected for arrangement only: osdi26-071_fig3, nsdi24-043_fig1, asplos25-147_fig2. Retrieval matches are generic; no source image, icon or layout is reproduced.\n')


COMMON_BRIEF = '''# Confirmed content brief for Fig1

The user approved producing three layout candidates from the preceding plan. This is a JOSS-oriented overview of implemented software and companion evidence handling, not a new detector architecture.

Task preparation freezes requests, model settings and actual provider outputs before a repeatable Dataset supplies text, labels and source identities. The core connects Dataset, Attack, Detector and Metrics. Attack touches only AI-labelled text, computes each transformation once, and shares byte-identical variants across detectors; human controls bypass the Attack. Clean AI originals are retained too. Detector may use the explicitly named full-text adaptation, with native-tokenizer chunk spans and character-weighted aggregation. Core Metrics uses strict threshold decisions and existing statistical functions.

Companion instrumentation incrementally records text identities, actual variants, chunks, scores and completion/failure status. Hash-checked offline replay and study analysis read those artifacts without rerunning generators, rewriters or detectors. Development-frozen thresholds and separately joined rewrite-quality records enter this companion analysis. A valid quality-record join does not certify fidelity, and quality is not an outcome-dependent exclusion filter. The companion calibrated analysis excludes the neutral sentinel separately; the core strict comparison alone is not presented as that calibrated rule.

All modules are existing project implementation or reused functionality. No novelty ranking against other platforms is implied. Four replaceable core interfaces, preparation, evidence recording and offline study analysis have intentionally distinct boundaries.

Sources: docs/architecture.md; humanizer_bench/runner.py; humanizer_bench/generation.py; humanizer_bench/detectors/fulltext.py; scripts/run_experiment.py; paper/zenodo/v2_review/manuscript.md §§3.1–3.4.

Caption draft: humanizer-bench separates frozen preparation, interchangeable evaluation interfaces, and companion evidence handling. AI variants are computed once and shared while human references remain unchanged. Incrementally saved text and chunk/score records support hash-checked replay and frozen-threshold analysis without new model inference; quality records remain separate evidence rather than a fidelity certificate or automatic filter.
'''

DESCRIPTIONS = {
    'A': 'Horizontal pipeline. The four interfaces form the main reading path; a companion archive/replay band underneath makes evidence reuse visible. Prepared inputs feed Dataset; study settings reach only offline study analysis.',
    'B': 'Layered modular architecture. The core is a compact two-by-two interface block; evidence artifacts and offline analysis occupy a separate right-hand column. This emphasizes replaceable responsibilities and the boundary around the small core.',
    'C': 'Execution / replay swimlanes. The four-interface execution path sits above a single saved-evidence bridge and a distinct offline lane. This emphasizes that new analysis starts from the saved archive rather than repeating model inference.',
}


def architecture_candidates():
    d = Diagram('A', 322, 'pipeline')
    d.common_top()
    d.container('core',12,91,480,122,'EVALUATION CORE · FOUR REPLACEABLE INTERFACES')
    d.core_row(122,'core')
    d.edge('prepared-dataset','prepared','dataset',[(18,43.5),(6,43.5),(6,144.5),(18,144.5)])
    d.node('archive',18,246,220,49,'Evidence archive', ['texts + variants + hashes','chunk spans · scores · completion status'],True)
    d.node('analysis',286,246,200,49,'Offline replay + study analysis',['hash checks · frozen-threshold decisions','quality joins · paired results'],True)
    d.edge('recording','core','archive',[(492,170),(497,170),(497,231),(128,231),(128,246)],notes='Companion instrumentation records evaluation inputs and outputs incrementally, not a core-package storage guarantee.')
    d.text(275,226,'Incremental recording; failures stay incomplete',6.8,anchor='middle')
    d.edge('replay','archive','analysis',[(238,270.5),(286,270.5)])
    d.edge('frozen-settings','settings','analysis',[(486,43.5),(501,43.5),(501,270.5),(486,270.5)],True)
    d.text(252,315,'Replay bypasses generation, rewriting and detector inference.',7,anchor='middle')
    d.save()

    d = Diagram('B',322,'layered')
    d.common_top()
    d.container('core',18,94,300,159,'FOUR CORE INTERFACES',title_x=174)
    d.node('dataset',30,125,125,45,'Dataset',['text · label · source','frozen identities'],parent='core')
    d.node('attack',180,125,125,45,'Attack',['AI only; rewrite once','share the exact variants'],parent='core')
    d.node('detector',30,195,125,45,'Detector',['optional full-text adapter','retains chunk evidence'],parent='core')
    d.node('metrics',180,195,125,45,'Metrics',['strict core decisions','rates · ranking · paired CIs'],parent='core')
    d.edge('prepared-dataset','prepared','dataset',[(92.5,65),(92.5,125)])
    d.edge('variants','dataset','attack',[(155,147.5),(180,147.5)])
    d.edge('scoring','attack','detector',[(242.5,170),(242.5,185),(92.5,185),(92.5,195)])
    d.edge('humans-bypass','dataset','detector',[(55,170),(55,195)])
    d.text(49,184,'originals',6.8,anchor='end')
    d.edge('summary','detector','metrics',[(155,217.5),(180,217.5)])
    d.node('archive',348,113.5,138,68,'Evidence archive',['texts + variants + hashes','chunk spans · scores','completion status'],True)
    d.node('analysis',348,219,138,68,'Offline study analysis',['hash-checked replay','frozen-threshold decisions','quality joins · paired results'],True)
    d.edge('recording','core','archive',[(318,168),(332,168),(332,147.5),(348,147.5)],notes='Incremental companion recording of core inputs and outputs.')
    d.text(426,199,'Saved evidence only',6.8)
    d.edge('replay','archive','analysis',[(417,181.5),(417,219)])
    d.edge('frozen-settings','settings','analysis',[(486,43.5),(501,43.5),(501,253),(486,253)],True)
    d.text(168,274,'Human + clean AI bypass Attack.',6.8,anchor='middle')
    d.text(168,286,'Failures remain explicitly incomplete.',6.8,anchor='middle')
    d.text(252,315,'Small standard-library core; model dependencies load lazily.',7,anchor='middle')
    d.save()

    d = Diagram('C',376,'custom')
    d.common_top()
    d.container('core',12,91,480,122,'EXECUTE · CORE INTERFACES + COMPANION RECORDING')
    d.core_row(122,'core')
    d.edge('prepared-dataset','prepared','dataset',[(18,43.5),(6,43.5),(6,144.5),(18,144.5)])
    d.node('archive',113,237,278,49,'Evidence archive',['texts + variants + hashes · chunk spans + scores','incremental checkpoints; failures remain incomplete'],True)
    d.edge('recording','core','archive',[(492,170),(497,170),(497,224),(252,224),(252,237)],notes='The companion records core evidence during execution.')
    d.container('replay-lane',12,310,480,52,'REPLAY',title_x=24)
    d.node('analysis',145,320,246,33,'Offline study analysis',['hash checks · frozen cutoffs · quality joins · paired results'],True,parent='replay-lane')
    d.edge('replay','archive','analysis',[(252,286),(252,320)])
    d.text(263,304,'No new model inference',6.8,anchor='start')
    d.edge('frozen-settings','settings','analysis',[(486,43.5),(501,43.5),(501,336.5),(391,336.5)],True)
    d.save()


def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,
        'axes.labelsize':8,'axes.titlesize':9,'xtick.labelsize':7,'ytick.labelsize':7,
        'legend.fontsize':7,'axes.spines.right':False,'axes.spines.top':False,
        'axes.edgecolor':'#72808D','axes.linewidth':.6,'text.color':INK,
        'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':MUTED,
        'pdf.fonttype':42,'svg.fonttype':'none','savefig.dpi':300})


def interval(ax, x, y, row, point, horizontal=False, alpha=.72):
    low, high = row['wilson95']
    estimate = row['estimate']
    err = [[estimate-low],[high-estimate]]
    kwargs = {'xerr':err} if horizontal else {'yerr':err}
    ax.errorbar(x,y,**kwargs,color=COLORS[point[0]],marker=MARKERS[point[1]],
        markerfacecolor='white' if point[1]==1 else COLORS[point[0]],
        markeredgewidth=.85,ms=4.4,lw=.75,capsize=2,alpha=alpha,zorder=3)


def scatter_point(ax, row, index):
    detector = row['detector']
    fpr, recall = row['human_fpr'], row['ai_recall']
    x,y = fpr['estimate'],recall['estimate']
    # Coordinates and both marginal intervals are copied unchanged, never jittered.
    ax.errorbar(x,y,xerr=[[x-fpr['wilson95'][0]],[fpr['wilson95'][1]-x]],
        yerr=[[y-recall['wilson95'][0]],[recall['wilson95'][1]-y]],
        color=COLORS[detector],marker=MARKERS[index],ms=4.8,
        markerfacecolor='white' if index==1 else COLORS[detector],
        markeredgewidth=.9,lw=.7,capsize=2,alpha=.78,zorder=4+index)


def legends(fig, y=.09, include_detectors=True):
    handles=[]
    if include_detectors:
        handles.extend(Line2D([],[],color=c,marker='o',lw=0,label=LABELS[k],ms=4) for k,c in COLORS.items())
    handles.extend(Line2D([],[],color=INK,marker=m,markerfacecolor='white' if i==1 else INK,lw=0,label=label,ms=4)
                   for i,(m,label) in enumerate(zip(MARKERS,POINT_LABELS)))
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,y),ncol=7 if include_detectors else 3,frameon=False,
               columnspacing=1.4,handletextpad=.4)


def polish_scatter(ax):
    ax.set_xlim(-.012,.45)
    ax.set_ylim(-.035,1.035)
    ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    ax.set_xticks([0,.1,.2,.3,.4])
    ax.set_yticks([0,.25,.5,.75,1])
    ax.grid(color='#E7EBEF',lw=.55)
    ax.set_axisbelow(True)
    ax.axvline(.05,color='#9FAAB4',lw=.7,ls=(0,(2,3)),zorder=1)


def save_plot(fig, variant, description):
    directory=OUT/('old_fig2_'+variant)
    directory.mkdir(exist_ok=True)
    for extension in ['svg','pdf','png']:
        fig.savefig(directory/('fig.'+extension),facecolor='white')
    sys.path.insert(0,str(Path('/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')))
    from visual_qa import audit_layout
    findings=audit_layout(fig)
    write_json(directory/'layout-audit.json',findings)
    (directory/'plan.md').write_text('# Old Fig2 '+variant+'\n\n'+description+'\n\nAll 24 archived task × detector × working-point observations, both rate estimates, and both Wilson intervals are retained. AI rewrites are pooled across the same three generators. No data jitter, inference, new confidence intervals, refitting, or filtering.\n')
    plt.close(fig)


def statistical_candidates(rows):
    style()
    cells={(r['view'],r['detector'],r['working_point']):r for r in rows}
    fig,axes=plt.subplots(1,2,figsize=(7,3.65),sharex=True,sharey=True)
    fig.subplots_adjust(left=.085,right=.985,top=.86,bottom=.28,wspace=.19)
    for ax,(view,title),letter in zip(axes,TASKS,'ab'):
        polish_scatter(ax)
        for detector in COLORS:
            for index,point in enumerate(POINTS):scatter_point(ax,cells[view,detector,point],index)
        ax.set_title(f'({letter})  {title}',loc='left',pad=10)
        ax.set_xlabel('Observed human FPR')
    axes[0].set_ylabel('Recall after v2b rewriting')
    legends(fig,y=.115)
    fig.text(.5,.064,'Wilson 95% intervals  ·  60 human / 180 AI texts per task',ha='center',fontsize=7,color=MUTED)
    fig.text(.5,.023,'All operating points: abstention 0/240. Dashed guide: 5% FPR; not a ROC curve.',ha='center',fontsize=6.8,color=MUTED)
    save_plot(fig,'A','Two task panels. Restrict the FPR axis to 0–45% (including every interval) instead of wasting most of a 0–100% frame. All discrete operating points remain in their exact original coordinates. Coincident/nearby estimates are not displaced; B and C separate them explicitly.')

    fig,axes=plt.subplots(2,2,figsize=(7,6.15))
    fig.subplots_adjust(left=.20,right=.985,top=.91,bottom=.195,hspace=.39,wspace=.20)
    for row_index,(view,title) in enumerate(TASKS):
        left,right=axes[row_index]
        for detector_index,detector in enumerate(COLORS):
            for j,point in enumerate(POINTS):
                y=11-(detector_index*3+j)
                row=cells[view,detector,point]
                for ax,key in [(left,'human_fpr'),(right,'ai_recall')]:
                    interval(ax,row[key]['estimate'],y,row[key],(detector,j),horizontal=True,alpha=.9)
        for ax in [left,right]:
            ax.set_ylim(-.65,11.65)
            ax.set_yticks(range(12))
            ax.grid(axis='x',color='#E7EBEF',lw=.55)
            ax.set_axisbelow(True)
            ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
            for y in [2.5,5.5,8.5]:ax.axhline(y,color='#DAE1E7',lw=.6)
        left.set_yticklabels([LABELS[k]+' · '+label for k in reversed(COLORS) for label in reversed(POINT_LABELS)],fontsize=6.8)
        right.set_yticklabels([])
        left.set_xlim(-.015,.45);left.set_xticks([0,.1,.2,.3,.4])
        right.set_xlim(-.035,1.035);right.set_xticks([0,.25,.5,.75,1])
        left.axvline(.05,color='#9FAAB4',lw=.7,ls=(0,(2,3)))
        left.set_title(f'({chr(97+row_index)})  {title}',loc='left',pad=12)
        left.set_xlabel('Observed human FPR')
        right.set_title('Same rows, complementary metric',loc='left',fontsize=8,color=MUTED,pad=12)
        right.set_xlabel('Recall after v2b rewriting')
    legends(fig,y=.065,include_detectors=False)
    fig.text(.5,.036,'Wilson 95% intervals  ·  60 human / 180 AI texts per task',ha='center',fontsize=7,color=MUTED)
    fig.text(.5,.012,'Abstention 0/240 at every point. FPR05 and Strict are fitted on development humans.',ha='center',fontsize=6.8,color=MUTED)
    save_plot(fig,'B','Aligned FPR/recall columns. Every detector/working-point row has separate marginal intervals. This trades page height for unambiguous reading of all 24 estimates and separates overlapping points without moving numeric coordinates.')

    fig,axes=plt.subplots(2,4,figsize=(7,4.75),sharex=True,sharey=True)
    fig.subplots_adjust(left=.085,right=.985,top=.88,bottom=.245,hspace=.34,wspace=.22)
    for i,(view,title) in enumerate(TASKS):
        for j,(detector,color) in enumerate(COLORS.items()):
            ax=axes[i,j];polish_scatter(ax)
            ax.set_xticks([0,.2,.4]);ax.set_yticks([0,.5,1])
            for index,point in enumerate(POINTS):scatter_point(ax,cells[view,detector,point],index)
            if i==0:ax.set_title(LABELS[detector],color=color,fontweight='bold',pad=10)
        row_heading_y = .969 if i == 0 else axes[i,0].get_position().y1 + .025
        fig.text(.085,row_heading_y,f'({chr(97+i)}) {title}',fontsize=7.6,fontweight='bold',ha='left')
    fig.supxlabel('Observed human FPR',y=.175,fontsize=8)
    fig.supylabel('Recall after v2b rewriting',x=.008,fontsize=8)
    legends(fig,y=.09,include_detectors=False)
    fig.text(.5,.047,'Wilson 95% intervals  ·  60 human / 180 AI texts per task  ·  abstention 0/240',ha='center',fontsize=6.8,color=MUTED)
    fig.text(.5,.012,'Dashed guide: 5% FPR. Three discrete operating points per panel; no ROC curve.',ha='center',fontsize=6.8,color=MUTED)
    save_plot(fig,'C','Task-by-detector small multiples. Shared axes maintain comparability and each panel holds only three operating points, reducing interference between detector-specific intervals. The numerical coordinates are identical to A and B.')


def main():
    raw=SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE_SHA,'Source statistics differ from the accepted figure manifest.'
    data=json.loads(raw)
    rows=[r for r in data['cells'] if r['view'] in dict(TASKS) and r['generator']=='pooled' and r['condition']=='instruct_paraphrase_v2b' and r['working_point'] in POINTS]
    assert len(rows)==24
    for row in rows:
        assert row['human_fpr']['denominator']==60 and row['ai_recall']['denominator']==180
        assert row['abstention_rate']['numerator']==0 and row['abstention_rate']['denominator']==240
        for key in ['human_fpr','ai_recall']:
            metric=row[key]
            assert metric['estimate']==metric['numerator']/metric['denominator']
            assert 0 <= metric['wilson95'][0] <= metric['estimate'] <= metric['wilson95'][1] <=1
        assert row['human_fpr']['wilson95'][1]<.45
    write_json(RECORDS/'plotted_cells.json',rows)
    architecture_candidates()
    statistical_candidates(rows)
    write_json(RECORDS/'generation_status.json',{'status':'candidate_rendering_complete','source_statistics_sha256':SOURCE_SHA,'statistical_cells':24,'rate_intervals':48,'model_inference':False,'old_files_written':False,'selection_pending':True})
    print('Generated Fig1 A/B/C SVG/specs and old Fig2 A/B/C SVG/PDF/PNG. Browser checks remain explicit.')


if __name__=='__main__':
    main()
