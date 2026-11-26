"""Create same-width review sheets and audit the untouched source files."""
from datetime import datetime, timezone
import hashlib
import html
import importlib.metadata
import json
from pathlib import Path
import subprocess
import time

from PIL import Image, ImageDraw, ImageFont
import pymupdf

START = time.perf_counter()
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
RECORDS = ROOT/'results/figure_redesign/20261123_round1'
VARIANTS = 'ABC'
GROUPS = {
    'fig1': {
        'title':'Fig1 · Software architecture',
        'zh':'Fig1 · 代码流程与软件框架',
        'names':['A  Pipeline + evidence band','B  Layered modular architecture','C  Execution / replay lanes'],
        'labels':['A · 横向流水线','B · 分层模块架构','C · 执行／重放双通道'],
        'notes':['主流程最直接，归档与重放位于下方。','强调四个接口与伴随审计流程的边界。','强调重放从证据档案开始，不再调用模型。'],
        'caption':'humanizer-bench separates frozen preparation, four interchangeable evaluation interfaces, and companion evidence handling. AI variants are computed once and shared across detectors; human references and clean AI inputs bypass transformation. Incremental text/chunk/score records and completion status support hash-checked replay without new model inference. Development-frozen thresholds and separate rewrite-quality records enter the companion study analysis, not the core decision rule. Quality joins do not certify fidelity or filter examples.',
    },
    'old_fig2': {
        'title':'Old Fig2 · Observed FPR and rewrite recall',
        'zh':'旧 Fig2 · 实际误报率与改写后召回率',
        'names':['A  Focused operating-point scatter','B  Aligned FPR / recall columns','C  Task-by-detector small multiples'],
        'labels':['A · 聚焦区间散点','B · 双指标对齐区间图','C · 任务 × 检测器分面'],
        'notes':['便于整体观察误报与召回的关系；保留重合点。','每个操作点独占一行，精确阅读最清楚，但占幅更高。','每格只有三个阈值点，便于比较各检测器的表现。'],
        'caption':'Recall after v2b rewriting versus actual held-out human false-positive rate at three frozen operating points. Every candidate displays the same 24 task × detector × operating-point observations, including all 48 archived marginal Wilson 95% intervals. Each task has 60 shared human references and 180 rewritten AI texts pooled across three generators. Default uses 0.5; Strict and FPR05 are fitted on 60 development humans with zero and three empirical exceedances, respectively. These development targets do not imply equal test FPR. Operational abstention is 0/240 at every displayed point. The discrete points are not a fitted ROC curve, and the intervals are marginal, not joint confidence regions. Source: results/v3_expansion/batch4/batch4_statistics.json, original Figure 2 source manifest E8/E13. All retained rewrites remain included and are not claimed to be fidelity-qualified evasion.',
    },
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def draw_sheets():
    font_directory=Path('/Users/zienzhu/.agents/skill-repos/FigGenie-paper-diagram-skill/skills/figgenie-paper-diagram/assets/fonts')
    title_font=ImageFont.truetype(str(font_directory/'texgyreheros-bold.otf'),25)
    label_font=ImageFont.truetype(str(font_directory/'texgyreheros-regular.otf'),21)
    pdf=pymupdf.open()
    for group,meta in GROUPS.items():
        width,gap,margin,header=900,24,24,104
        images=[]
        for version in VARIANTS:
            with Image.open(OUT/f'{group}_{version}/fig.png') as original:
                image=original.convert('RGB')
                height=round(image.height*width/image.width)
                images.append(image.resize((width,height),Image.Resampling.LANCZOS))
        height=max(image.height for image in images)
        sheet=Image.new('RGB',(2*margin+3*width+2*gap,header+height+24),'white')
        draw=ImageDraw.Draw(sheet)
        draw.text((margin,12),meta['title']+'  |  A / B / C',font=title_font,fill='#213547')
        for i,(image,label) in enumerate(zip(images,meta['names'])):
            x=margin+i*(width+gap)
            draw.text((x,59),label,font=label_font,fill='#177F7D')
            sheet.paste(image,(x,header))
            if i:draw.line([(x-gap//2,57),(x-gap//2,header+height)],fill='#DAE1E7',width=1)
        sheet.save(OUT/f'{group}_comparison.png')

        documents=[pymupdf.open(OUT/f'{group}_{version}/fig.pdf') for version in VARIANTS]
        page_height=max(document[0].rect.height for document in documents)+77
        page=pdf.new_page(width=3*504+48,height=page_height)
        page.insert_text((12,20),meta['title']+' | equal-width candidate comparison',fontsize=12,fontname='hebo',color=(.13,.21,.28))
        for index,(document,label) in enumerate(zip(documents,meta['names'])):
            x=12+index*516
            page.insert_text((x,48),label,fontsize=10,fontname='helv',color=(.09,.50,.49))
            rect=pymupdf.Rect(x,63,x+504,63+document[0].rect.height)
            page.show_pdf_page(rect,document,0)
            document.close()
    pdf.save(OUT/'comparison.pdf')
    pdf.close()


def gallery():
    sections=[]
    for group,meta in GROUPS.items():
        cards=[]
        for version,label,note in zip(VARIANTS,meta['labels'],meta['notes']):
            cards.append(f'''<article><h3>{label}</h3><p>{note}</p>
<button class="preview" onclick="zoom('{group}_{version}/fig.png','{label}')" aria-label="放大 {label}"><img src="{group}_{version}/fig.png" alt="{label}"></button>
<footer><a href="{group}_{version}/fig.pdf" target="_blank">矢量 PDF</a><a href="{group}_{version}/fig.svg" target="_blank">可编辑 SVG</a><a href="{group}_{version}/fig.png" target="_blank">PNG 原图</a></footer></article>''')
        sections.append(f'''<section><h2>{meta['zh']}</h2><div class="grid">{''.join(cards)}</div>
<details><summary>图注与证据说明</summary><p>{html.escape(meta['caption'])}</p></details></section>''')
    document='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>图件候选 · 首轮对照</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#213547;font-family:Arial,"PingFang SC",sans-serif}main{padding:28px;max-width:2200px;margin:auto}h1{font-size:25px;margin:0 0 10px}h2{font-size:20px;margin:0 0 18px}h3{font-size:17px;margin:0 0 9px}p{line-height:1.65}header p{color:#647586;margin:0 0 28px}section{margin:32px 0 45px}.grid{display:grid;grid-template-columns:repeat(3,minmax(360px,1fr));gap:18px;align-items:start}article{background:white;border:1px solid #d8e1e8;border-radius:10px;padding:18px;overflow:hidden}article p{font-size:13px;color:#647586;min-height:42px;margin:0 0 10px}.preview{padding:0;border:0;display:block;background:white;cursor:zoom-in;width:100%}.preview img{display:block;width:100%;height:auto}footer{display:flex;gap:18px;border-top:1px solid #e7ebef;padding-top:14px;margin-top:12px;font-size:13px}a{color:#177f7d}details{font-size:13px;color:#647586;margin-top:14px}details p{max-width:1200px}dialog{border:0;border-radius:10px;padding:16px;width:96vw;max-width:none;height:94vh;max-height:none}dialog::backdrop{background:#142737bc}.zoom-head{position:sticky;top:0;background:white;display:flex;align-items:center;justify-content:space-between;padding:0 8px 12px}.zoom-head button{cursor:pointer;padding:8px 16px;border:1px solid #a8b8c5;border-radius:6px;background:white}.zoom-image{display:block;margin:0 auto;width:auto;max-width:100%;height:auto}.scroll{overflow:auto}.links{display:flex;gap:22px;font-size:13px}@media(max-width:1160px){.scroll{overflow-x:auto}.grid{width:max-content;grid-template-columns:repeat(3,420px)}}
</style><main><header><h1>Fig1 与旧 Fig2 · 第一轮候选</h1><p>六张候选，同组按相同宽度显示。点击图可放大。原始数据、旧图和旧稿未修改；选定版本后再精修。</p><div class="links"><a href="comparison.pdf" target="_blank">两页矢量并排对照</a><a href="fig1_comparison.png" target="_blank">Fig1 并排原图</a><a href="old_fig2_comparison.png" target="_blank">旧 Fig2 并排原图</a></div></header><div class="scroll">'''+''.join(sections)+'''</div><p>可直接回复，例如“Fig1 A，旧 Fig2 C”。也可以指出保留哪版结构、借用哪版细节。这一轮尚未替换正文图或确定最终编号。</p></main><dialog id="zoom"><div class="zoom-head"><strong id="zoom-label"></strong><button onclick="document.querySelector('dialog').close()">关闭</button></div><img id="zoom-image" class="zoom-image" alt="放大候选图"></dialog><script>function zoom(src,label){document.getElementById('zoom-image').src=src;document.getElementById('zoom-label').textContent=label;document.querySelector('dialog').showModal()}</script></html>'''
    (OUT/'comparison.html').write_text(document)
    (OUT/'captions.md').write_text('\n\n'.join('## '+meta['zh']+'\n\n'+meta['caption'] for meta in GROUPS.values())+'\n')


def audit():
    protected=json.loads((RECORDS/'protected_files_before.json').read_text())
    differences=[relative for relative,digest in protected.items() if not (ROOT/relative).is_file() or sha(ROOT/relative)!=digest]
    assert not differences, differences
    statistics=json.loads((ROOT/'results/v3_expansion/batch4/batch4_statistics.json').read_text())
    plotted=json.loads((RECORDS/'plotted_cells.json').read_text())
    original={(row['view'],row['detector'],row['working_point']):row for row in statistics['cells'] if row['generator']=='pooled' and row['condition']=='instruct_paraphrase_v2b'}
    assert len(plotted)==24
    assert all(original[row['view'],row['detector'],row['working_point']]==row for row in plotted)
    files=[]
    for group in GROUPS:
        for version in VARIANTS:
            folder=OUT/f'{group}_{version}'
            for suffix in ['svg','pdf','png']:
                path=folder/f'fig.{suffix}'
                assert path.is_file() and path.stat().st_size>100
                files.append({'path':str(path.relative_to(ROOT)),'sha256':sha(path)})
            with pymupdf.open(folder/'fig.pdf') as document:
                assert len(document)==1
                assert len(document[0].get_images())==0,'Scientific/vector candidate contains a rasterized plot'
                assert all(font[2]!='Type3' for font in document[0].get_fonts(full=True))
            if group=='fig1':
                lint=json.loads((folder/'fig.lint.json').read_text())
                assert lint['errors']==0
    libraries={}
    for package in ['matplotlib','numpy','pillow','playwright','torch','transformers','datasets']:
        try:libraries[package]=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:libraries[package]=None
    manifest={
        'kind':'offline_figure_layout_candidates', 'status':'completed',
        'utc_timestamp':datetime.now(timezone.utc).isoformat(),
        'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'git_branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
        'dataset':statistics['dataset'],'split':statistics['split'],
        'detectors':list(['fast','hc3','radar','desklib']),
        'attack':'instruct_paraphrase_v2b (saved, no new generation)',
        'actual_corpus_size_per_task':{'human':60,'rewritten_ai':180},
        'thresholds':'All archived detector-specific thresholds for default_0.5, cal_fpr_strict and cal_fpr05; exact values in plotted_cells.json',
        'seed':statistics['seed'],
        'source_model_configurations':json.loads((ROOT/'paper/zenodo/v2_review/model-configurations.json').read_text()),
        'statistics_input':{'path':'results/v3_expansion/batch4/batch4_statistics.json','sha256':sha(ROOT/'results/v3_expansion/batch4/batch4_statistics.json')},
        'protected_files_checked':len(protected),'protected_file_changes':differences,
        'statistical_observations':24,'original_marginal_rate_intervals':48,
        'no_new_inference':True,'no_threshold_refit':True,'no_data_point_jitter':True,
        'no_new_uncertainty_estimates':True,
        'library_versions':libraries,'wall_clock_seconds_packaging_and_audit':round(time.perf_counter()-START,3),
        'wall_clock_seconds':round(time.time()-(RECORDS/'protected_files_before.json').stat().st_mtime,3),
        'timing_scope':'From completed source-hash freeze to packaging audit, including candidate layout review and rendering.',
        'candidate_outputs':files,'user_selection':'pending; no original manuscript figure replaced',
        'architecture_check_notes':{
            'container_edge':'The recording arrow originates at the evaluation boundary, intentionally representing companion instrumentation across core inputs/outputs.',
            'B_width':'A two-column modular overview is deliberate for this candidate; it is not asserted to be a single-column systems-paper layout.',
            'C_height':'The execution/replay candidate intentionally uses more vertical space; compare its footprint with A before selecting.',
        },
        'raw_data_scope':'Reads the accepted summary statistics only. Does not open, rewrite or regenerate raw text/score archives.',
    }
    (RECORDS/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print('Verified',len(protected),'protected files unchanged; all 24 cells and 48 intervals match the accepted source.')
    print('Six single-page vector PDFs verified: no raster plots and no Type3 fonts.')


if __name__=='__main__':
    draw_sheets()
    gallery()
    audit()
