"""Package independent candidate figures for local side-by-side review."""
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import subprocess
import sys
import time
import zipfile

from PIL import Image, ImageDraw, ImageFont
import pymupdf

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
RECORDS = ROOT / 'results/figure_redesign/20261123_round2'
FONTS = Path('/Users/zienzhu/.agents/skill-repos/FigGenie-paper-diagram-skill/skills/figgenie-paper-diagram/assets/fonts')
SCRIPT = Path('/Users/zienzhu/.codex/skills/figgenie-paper-diagram/scripts/embed_fonts.py')
START = time.perf_counter()
GROUPS = {
    'old_fig1': {
        'title': 'Old Fig1 | Threshold transfer', 'zh': '旧 Fig1 · 阈值迁移（正文）',
        'names': ['A | Detector facets', 'B | Working-point forests'],
        'labels': ['A · 按检测器分面', 'B · 按工作点分面'],
        'caption': 'Human false-positive rates on the development split (Dev) and the held-out Car-Free Cities (Cars) and Exploring Venus (Venus) tasks, for four detectors and three fixed working points. Each split has 60 human essays. Points and Wilson 95% intervals are copied unchanged from the registered development statistics and the held-out statistics. Default uses score > 0.5. Strict and FPR05 have zero and three development exceedances, respectively; these fitted targets do not guarantee corresponding test FPRs. Humans shared across generators are shown once. Human abstention is 0/60 for every displayed detector-split combination. The common FPR viewport is 0-50%, with padding, and contains every interval. A separates detectors; B separates working points and encodes detector identity by both color and shape. No connecting curve or new uncertainty estimate is implied.',
        'sources': ['results/v3_expansion/registrations/v3_batch4_registration.json', 'results/v3_expansion/batch4/batch4_statistics.json'],
    },
    'old_fig3': {
        'title': 'Old Fig3 | Ranking robustness', 'zh': '旧 Fig3 · 改写后的排序能力（正文）',
        'names': ['A | Task-level comparison', 'B | Condition-level forests'],
        'labels': ['A · 同一任务内集中比较', 'B · 按改写条件拆分'],
        'caption': 'Pooled AUROC before transformation (Clean), after sentence merging (Merge), and after the new paragraph-level instruction rewrite (v2b), for each task and detector. Each task contains 60 human references and 180 AI texts pooled across Qwen, Mistral and Gemma. Error bars are the archived class-stratified bootstrap 95% intervals (4,000 resamples, seed 0). The dashed 0.5 line marks chance ranking, not a plotting grid. All retained outputs and neutral scores remain in the analysis; whole-document abstention is 0/240 in the displayed cells. AUROC describes ordering, not frozen-threshold recall, and no between-condition significance is inferred from marginal interval overlap. The same 24 estimates and intervals appear in both layouts.',
        'sources': ['results/v3_expansion/batch4/batch4_statistics.json'],
    },
    'old_fig4': {
        'title': 'Old Fig4 | Historical score distributions', 'zh': '旧 Fig4 · 历史分数分布（拟移附录）',
        'names': ['A | Empirical CDFs', 'B | Boxes + exact-score dots'],
        'labels': ['A · 累积分布', 'B · 箱线与全部原始分数点'],
        'caption': 'Historical clean-score distributions for the Fast-DetectGPT full-text variant (Fast) and HC3 RoBERTa (HC3), separated by generator. Each generator view contains 30 AI essays and the same 30 human references; shared humans are repeated only for within-panel comparison, not counted as independent replications. A shows empirical cumulative distributions without smoothing. B shows every saved score; boxes span the interquartile range, the internal line is the median, and whiskers extend to the most extreme values within 1.5 IQR. Dots outside whiskers remain displayed. Dot stacking changes only the categorical lane, never the score. Dashed vertical lines mark the unchanged strict score > 0.5 decision threshold. Fast uses a linear score axis; HC3 uses symlog with a linear region below 0.01, explicitly identified in the panel titles. HC3 clean Qwen AUROC is 1.0 while recall is 1/30 at 0.5; FPR is 0/30 and abstention 0/60 for that cell. These historical diagnostics are not the new v2b experiment.',
        'sources': ['results/portable/20261121-200424-844356/humanizer-essay-demo.zip', 'results/v3_mining/v3_mining_review_candidate.zip'],
    },
    'old_fig5': {
        'title': 'Old Fig5 | First chunk versus full text', 'zh': '旧 Fig5 · 首段与全文判定（拟移附录）',
        'names': ['A | Horizontal first/full forests', 'B | Stacked categorical panels'],
        'labels': ['A · 横向对齐区间图', 'B · 上下紧凑分面'],
        'caption': 'Historical decisions using the first saved chunk (open circles) or the character-weighted mean over all saved chunks (filled squares), at the frozen strict score > 0.5 threshold. Within each detector, the Human FPR category shows false positives among the 30 shared human references; every other category shows AI recall among 30 essays for the named generator and condition. Clean, merge and instruction retain their historical meanings; instruction here is the original control, not v2b. Error bars are the archived Wilson 95% intervals. First/full observations use the same texts and are not independent. Abstention is 0/60 for every displayed strategy-cell combination. Both candidates contain the same 28 estimates and intervals, with human FPR deduplicated across conditions and generators. These adapted full-text scores are not claimed to be the original native document-level detector methods.',
        'sources': ['results/v3_mining/chunk_aggregation_sensitivity.json', 'results/v3_mining/v3_mining_review_candidate.zip'],
    },
    'old_fig6': {
        'title': 'Old Fig6 | Transitions and edit intensity', 'zh': '旧 Fig6 · 判定翻转与编辑强度（正文）',
        'names': ['A | Lost/Recovered + pooled edits', 'B | Full transitions + generator facets'],
        'labels': ['A · 翻转条形与合并散点', 'B · 全部状态计数与生成器分面'],
        'caption': 'Historical transition counts and per-item editing intensity at the unchanged strict score > 0.5 threshold. Each detector-generator-transformation cell contains all 30 AI essays, including outputs unchanged or changed only in formatting. Lost denotes TP to FN and Recovered denotes FN to TP. In A, hatching denotes Lost and solid fill denotes Recovered; unshown bars have count zero. In B, all four transition counts are displayed and every row sums to 30; TP/FN refer to the clean and rewritten decisions in that order. Scatter panels retain all 240 detector-specific paired records across both rewrite controls, without jitter or fitted trends. Horizontal coordinates are the archived whitespace-token dissimilarity and vertical coordinates are rewritten minus clean score. A uses generator marker shapes and edit-category fills; B facets generators and uses edit-category marker shapes. The common x-axis extends to 50% and contains all observations (maximum below 46.6%). Edit categories are post hoc descriptions, not fidelity certification or causal evidence. The historical instruction control is not the new v2b rewrite.',
        'sources': ['results/v3_mining/transition_anatomy.json', 'results/v3_mining/v3_mining_review_candidate.zip'],
    },
    'old_figA1': {
        'title': 'Old FigA1 | Nested cohort comparison', 'zh': '旧 FigA1 · 嵌套样本对照（附录）',
        'names': ['A | Cohorts within metric forests', 'B | Metrics within detector facets'],
        'labels': ['A · 按指标比较两个样本组', 'B · 按检测器比较两个样本组'],
        'caption': 'Nested Car-Free Cities views with matched generator composition. The smaller view contains 30 human essays and 60 AI texts (30 each from Qwen and Mistral); the expanded view contains 60 humans and 120 AI texts. Both Clean and the new v2b rewrite are shown, including newly generated v2b outputs for the historical-source subset; no legacy Gemma cohort is implied. Recall uses the unchanged development-frozen FPR05 thresholds and archived Wilson 95% intervals. AUROC uses the archived class-stratified bootstrap 95% intervals (4,000 resamples, seed 0). A facets conditions and metrics, with marker fill/shape distinguishing cohorts. B facets conditions and detectors, with marker fill/shape distinguishing metrics and the horizontal axis identifying cohort size. All 32 estimates and intervals are identical across candidates. Whole-document abstention is 0/90 in the smaller view and 0/180 in the expanded view. Samples overlap and are descriptive, not independent replications; no difference intervals are manufactured from marginal intervals.',
        'sources': ['results/v3_expansion/batch4/batch4_statistics.json'],
    },
}
COMPACT_CAPTION = ('Recall after v2b rewriting versus actual held-out human false-positive rate at the three frozen working points. Each task contains 60 shared human references and 180 AI rewrites pooled across Qwen, Mistral and Gemma. All 24 points and 48 marginal Wilson 95% intervals are unchanged from the selected C refinement, as are the data limits, semantic colors and working-point marker encodings. Total abstention is 0/240 at every point. Only the panel spacing, outer margins and overall height change; frame clearance is preserved. The points are discrete operating points, not an ROC curve. Strict and FPR05 are fitted development targets, not guarantees of test FPR.')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def embed_fonts():
    logs = []
    for folder in sorted(p.parent for p in OUT.glob('*/fig.svg')):
        # The embedding utility quotes a fallback stack; feeding matplotlib's
        # already single-quoted CSS value nests quotes and breaks the family.
        # Normalize that CSS spelling in an isolated intermediate, not the data.
        portable_source = RECORDS / 'portable_svg_sources' / f'{folder.name}.svg'
        portable_source.parent.mkdir(exist_ok=True)
        portable_source.write_text((folder / 'fig.svg').read_text().replace("font-family: 'Arimo'", 'font-family: Arimo'))
        result = subprocess.run([sys.executable, str(SCRIPT), str(portable_source),
                                 '-o', str(folder / 'fig.embedded.svg'), '--font', 'arial', '--no-cjk', '--strict'],
                                capture_output=True, text=True)
        logs.append(result.stdout + result.stderr)
        assert result.returncode == 0, logs[-1]
    (RECORDS / 'font_embedding.log').write_text('\n'.join(logs))


def draw_sheets():
    title_font = ImageFont.truetype(str(FONTS / 'Arimo-Bold.ttf'), 26)
    label_font = ImageFont.truetype(str(FONTS / 'Arimo-Regular.ttf'), 22)
    pdf = pymupdf.open()
    compact = pymupdf.open(OUT / 'old_fig2_compact/fig.pdf')
    page = pdf.new_page(width=540, height=compact[0].rect.height + 165)
    page.insert_font(fontname='Arimo', fontfile=str(FONTS / 'Arimo-Regular.ttf'))
    page.insert_text((18, 23), 'Selected old Fig2 C | Compact revision', fontsize=12, fontname='Arimo', color=(.13, .21, .28))
    page.show_pdf_page(pymupdf.Rect(18, 42, 522, 42+compact[0].rect.height), compact, 0)
    rect = pymupdf.Rect(22, 53+compact[0].rect.height, 518, page.rect.height-10)
    assert page.insert_textbox(rect, COMPACT_CAPTION, fontsize=8.5, fontname='Arimo', color=(.27, .33, .38)) >= 0
    compact.close()
    for group, meta in GROUPS.items():
        width, gap, margin, header = 1100, 30, 22, 110
        images = []
        for version in 'AB':
            with Image.open(OUT / f'{group}_{version}/fig.png') as original:
                target_height = round(original.height * width / original.width)
                images.append(original.convert('RGB').resize((width, target_height), Image.Resampling.LANCZOS))
        height = max(im.height for im in images)
        sheet = Image.new('RGB', (2*margin + 2*width + gap, header+height+20), 'white')
        draw = ImageDraw.Draw(sheet)
        draw.text((margin, 12), meta['title'], font=title_font, fill='#213547')
        for j, (im, label) in enumerate(zip(images, meta['names'])):
            x = margin + j*(width+gap)
            draw.text((x, 65), label, font=label_font, fill='#177F7D')
            sheet.paste(im, (x, header))
        sheet.save(OUT / f'{group}_comparison.png', dpi=(300, 300))
        documents = [pymupdf.open(OUT / f'{group}_{v}/fig.pdf') for v in 'AB']
        height_pt = max(doc[0].rect.height for doc in documents)
        page = pdf.new_page(width=1056, height=height_pt+165)
        page.insert_font(fontname='Arimo', fontfile=str(FONTS / 'Arimo-Regular.ttf'))
        page.insert_text((16, 22), meta['title']+' | equal-width comparison', fontsize=12, fontname='Arimo', color=(.13, .21, .28))
        for j, (doc, label) in enumerate(zip(documents, meta['names'])):
            x = 16 + j*520
            page.insert_text((x, 46), label, fontsize=10, fontname='Arimo', color=(.09, .50, .49))
            page.show_pdf_page(pymupdf.Rect(x, 60, x+504, 60+doc[0].rect.height), doc, 0)
            doc.close()
        rect = pymupdf.Rect(20, height_pt+73, 1036, page.rect.height-12)
        assert page.insert_textbox(rect, meta['caption'], fontsize=8.5, fontname='Arimo', color=(.27, .33, .38)) >= 0
    pdf.save(OUT / 'comparison.pdf', garbage=4, deflate=True)
    pdf.close()


def gallery():
    sections = []
    for group, meta in GROUPS.items():
        cards = []
        for v, label in zip('AB', meta['labels']):
            path = f'{group}_{v}'
            cards.append(f'''<article><h3>{label}</h3><button class="preview" onclick="zoom('{path}/fig.png','{meta['zh']} {v}')" aria-label="放大 {meta['zh']} {v}"><img src="{path}/fig.png" alt="{meta['zh']} {v}"></button><footer><a href="{path}/fig.pdf">矢量 PDF</a><a href="{path}/fig.embedded.svg">可编辑 SVG</a><a href="{path}/fig.png">PNG 原图</a></footer></article>''')
        sections.append(f'''<section id="{group}"><h2>{meta['zh']}</h2><div class="grid">{''.join(cards)}</div><details><summary>图注与来源</summary><p>{html.escape(meta['caption'])}</p><p>{'<br>'.join(html.escape(s) for s in meta['sources'])}</p></details></section>''')
    links = ''.join(f'<a href="#{key}">{meta["zh"].split(" · ")[0]}</a>' for key, meta in GROUPS.items())
    (OUT / 'comparison.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>第二轮论文图件对照</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#213547;font-family:Arial,"PingFang SC",sans-serif}main{padding:28px;max-width:2200px;margin:auto}h1{font-size:25px;margin:0 0 12px}h2{font-size:20px;margin:0 0 16px}h3{font-size:17px;margin:0 0 14px}p{line-height:1.65}header p{color:#5b6b78;margin:0 0 18px}section{margin:36px 0 44px}.grid{display:grid;grid-template-columns:repeat(2,minmax(340px,1fr));gap:18px;align-items:start}article{background:white;border:1px solid #d8e1e8;border-radius:8px;padding:18px;overflow:hidden}.preview{padding:0;border:0;display:block;background:white;cursor:zoom-in;width:100%}.preview img{display:block;width:100%;height:auto}footer,nav{display:flex;gap:20px;flex-wrap:wrap;font-size:14px}footer{border-top:1px solid #e7ebef;padding-top:14px;margin-top:12px}a{color:#177f7d}details{font-size:13px;color:#5b6b78;margin-top:16px}details p{max-width:1400px}dialog{border:0;border-radius:8px;padding:16px;width:96vw;max-width:none;height:94vh;max-height:none}dialog::backdrop{background:#142737bc}.zoom-head{position:sticky;top:0;background:white;display:flex;justify-content:space-between;padding:0 8px 12px}.zoom-head button{padding:8px 16px;cursor:pointer;border:1px solid #a8b8c5;border-radius:5px;background:white}.zoom-image{display:block;margin:auto;max-width:100%;height:auto}.compact{max-width:1200px}summary{cursor:pointer}@media(max-width:800px){main{padding:16px}.grid{grid-template-columns:1fr}}
</style><main><header><h1>论文图件 · 第二轮并排对照</h1><p>每张左 A、右 B，按相同宽度展示。点击可放大。旧编号暂时保留，选定后再精修和重编号；原始数据、旧稿、旧图及前两轮成果均未改动。</p><nav><a href="comparison.pdf">七页矢量对照 PDF</a>'''+links+'''</nav></header><section><h2>已选旧 Fig2 C · 紧凑版</h2><article class="compact"><button class="preview" onclick="zoom('old_fig2_compact/fig.png','旧 Fig2 C · 紧凑版')" aria-label="放大旧 Fig2 C"><img src="old_fig2_compact/fig.png" alt="旧 Fig2 C 紧凑版"></button><footer><a href="old_fig2_compact/fig.pdf">矢量 PDF</a><a href="old_fig2_compact/fig.embedded.svg">可编辑 SVG</a></footer></article><details><summary>图注</summary><p>'''+html.escape(COMPACT_CAPTION)+'''</p></details></section>'''+''.join(sections)+'''<p>可直接回复“旧1 A、旧3 B、旧4 A、旧5 A、旧6 B、A1 A”。本轮没有替换论文正文图，也没有改动 Fig1 已选版本。</p></main><dialog id="zoom"><div class="zoom-head"><strong id="zoom-label"></strong><button onclick="document.querySelector('dialog').close()">关闭</button></div><img id="zoom-image" class="zoom-image" alt="放大图"></dialog><script>function zoom(src,label){document.getElementById('zoom-image').src=src;document.getElementById('zoom-label').textContent=label;document.querySelector('dialog').showModal()}</script></html>''')
    captions = ['# Captions (outside the figure artwork)', '## Selected old Fig2 C, compact revision', COMPACT_CAPTION]
    for meta in GROUPS.values():
        captions.extend(['## '+meta['title'], meta['caption'], 'Sources: '+', '.join(meta['sources'])])
    (OUT / 'captions.md').write_text('\n\n'.join(captions)+'\n')


def audit():
    protected = json.loads((RECORDS / 'protected_files_before.json').read_text())
    changed = [s for s, expected in protected.items() if not (ROOT/s).is_file() or sha(ROOT/s) != expected]
    assert not changed, changed
    artists = json.loads((RECORDS / 'artist_data_audit.json').read_text())['artists']
    for group, expected in [('old_fig1', 36), ('old_fig3', 24), ('old_fig5', 28), ('old_figA1', 32)]:
        for version in 'AB':
            assert sum(a['figure'] == f'{group}_{version}' for a in artists) == expected
    assert sum(a['figure'] == 'old_fig2_compact' for a in artists) == 24
    pdf_audits = []
    for path in sorted(OUT.glob('*/fig.pdf')):
        with pymupdf.open(path) as doc:
            assert len(doc) == 1 and not doc[0].get_images()
            assert all(font[2] != 'Type3' for font in doc[0].get_fonts(full=True))
            for font in doc[0].get_fonts(full=True):
                assert doc.extract_font(font[0])[3], 'Font not embedded'
            pdf_audits.append({'path': str(path.relative_to(ROOT)), 'raster_images': 0,
                               'font_types': sorted({font[2] for font in doc[0].get_fonts(full=True)})})
    assert len(pdf_audits) == 13
    with pymupdf.open(OUT / 'comparison.pdf') as doc:
        assert len(doc) == 7
        for i, page in enumerate(doc):
            assert not page.get_images()
            page.get_pixmap(dpi=90).save(RECORDS / f'comparison_page_{i+1}.png')
    sys.path.insert(0, '/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
    from check_figure import check_figure
    compliance = []
    for path in sorted(OUT.glob('*/fig.*')):
        if path.suffix not in ['.pdf', '.png', '.svg']:
            continue
        issues, info = check_figure(str(path), min_dpi=300)
        assert not any(severity == 'FAIL' for severity, _ in issues), (path, issues)
        compliance.append({'path': str(path.relative_to(ROOT)), 'issues': issues, 'info': info})
    write = lambda path, data: path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    write(RECORDS / 'export_compliance.json', compliance)
    write(RECORDS / 'protected_files_after.json', {'checked': len(protected), 'changes': changed, 'status': 'passed'})
    write(RECORDS / 'pdf_vector_font_audit.json', pdf_audits)
    manifest = json.loads((RECORDS / 'manifest.json').read_text())
    manifest.update({'status': 'packaged_pending_final_visual_review', 'protected_files_checked': len(protected),
                      'protected_file_changes': changed, 'vector_pdfs_verified': len(pdf_audits),
                      'comparison_pdf_pages': 7, 'user_selection': 'pending',
                      'outputs': [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p)}
                                  for p in sorted(OUT.rglob('*')) if p.is_file()],
                      'packaging_wall_clock_seconds': time.perf_counter()-START})
    write(RECORDS / 'manifest.json', manifest)
    print('Packaged six two-version comparisons plus compact Fig2. Protected files unchanged:', len(protected))


if __name__ == '__main__':
    embed_fonts()
    draw_sheets()
    gallery()
    audit()
