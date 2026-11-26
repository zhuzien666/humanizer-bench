"""Local review package, captions and export verification for selected revisions."""
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import sys
import time

import pymupdf
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECORDS = ROOT / 'results/figure_redesign/20261123_selected_v2'
ROUND2 = ROOT / 'paper/figure_candidates/20261123_round2'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROUND2))
import package_review as previous_package

FONTS = previous_package.FONTS
MANIFEST = json.loads((RECORDS/'manifest.json').read_text())
MODE = MANIFEST['fig5_mode']
CONFIRMED = MANIFEST['fig5_scope_confirmation'] != 'pending'
FIG5_QWEN = ('Historical Qwen case study of first-saved-chunk versus character-weighted full-text decisions. '
    'Both detector panels include the same 30 shared human references and 30 Qwen essays per condition, at strict score > 0.5. '
    'Open circles use the first saved chunk; filled squares use the character-weighted mean of all saved chunks. '
    'Human FPR uses 30 human texts, and the three recall categories each use 30 AI texts. Error bars are unchanged Wilson 95% confidence intervals. '
    'All displayed first/full cells have whole-document abstention 0/60. Clean, merge and instruction are historical conditions; instruction is not the newer v2b rewrite. '
    'Fast merge recall changes from 26/30 to 28/30, while the other displayed threshold recalls are unchanged. '
    'Mistral is omitted from this focused view, not evidence that strategy effects are specific to Qwen. Complete generator-level results remain archived separately. '
    'The figure displays threshold decisions, not ranking sensitivity or a paired-difference confidence interval.')
GROUPS = {
    'old_fig1': {'title':'Old Fig1 | Threshold transfer', 'zh':'旧 Fig1 · 阈值迁移',
        'change':'选定 A，图形保持不变。', 'caption':previous_package.GROUPS['old_fig1']['caption'].replace(
            'A separates detectors; B separates working points and encodes detector identity by both color and shape. ',
            'Detector identity uses facets; Default, Strict and FPR05 use filled circles, open squares and filled triangles, respectively. ')},
    'old_fig2': {'title':'Old Fig2 C | Two working points', 'zh':'旧 Fig2 C · 两种工作点',
        'change':'删除 FPR05 组，只比较 Default 与 Strict。保留紧凑排版。',
        'caption':'Recall after v2b rewriting against actual held-out human FPR for Default (filled circles) and development-frozen Strict (open squares). '
          'FPR05 is omitted from this focused comparison but retained in the complete archived results. '
          'Each task has 60 shared human references and 180 rewritten AI texts pooled across Qwen, Mistral and Gemma. '
          'The 16 observations have marginal Wilson 95% confidence intervals. Horizontal intervals refer to human FPR; vertical intervals refer to AI recall. '
          'They are not joint confidence regions or an ROC curve. Strict has zero empirical exceedances among the 60 development humans, not a guarantee of zero held-out FPR. '
          'Operational abstention is 0/240 in every displayed cell. Retained rewrites are not filtered for favorable scores or claimed to be fidelity-certified evasion.'},
    'old_fig3': {'title':'Old Fig3 A | Ranking above chance', 'zh':'旧 Fig3 A · 排序能力',
        'change':'选定 A，纵轴从 0.5 开始。所有点和区间均完整保留。',
        'caption':previous_package.GROUPS['old_fig3']['caption'].replace('The dashed 0.5 line marks chance ranking, not a plotting grid. ',
          'The vertical axis begins at the chance-ranking value 0.5; all 24 original estimates and their complete confidence intervals remain in the viewport. No interval is clipped. ').replace(
          'The same 24 estimates and intervals appear in both layouts.', 'Categorical conditions are not connected by a fitted trend.')},
    'old_fig4': {'title':'Old Fig4 B | Scores and threshold choices', 'zh':'旧 Fig4 B · 分数与三种阈值',
        'change':'去掉箱线，仅保留全部分数散点与三种阈值参考虚线。',
        'caption':'Historical clean document scores, shown without boxes or fitted densities. Each generator view contains 30 AI essays and the same 30 human references; '
          'the repeated human display does not increase the sample size. Score coordinates are unchanged; categorical dot stacking only separates overlapping observations. '
          'Human scores are gray and AI scores teal. The three reference-line styles identify Default, Strict and FPR05 thresholds, respectively. '
          'The respective thresholds are 0.500, 0.718 and 0.553 for Fast, and 0.500, 0.0834 and 0.0260 for HC3 (rounded for this caption only). '
          'Full-precision values from the frozen 60-human development registration are used in the artwork. The latter two thresholds are overlaid as post-hoc references on historical test scores, '
          'not portrayed as having been used in the original historical experiment or fitted on these test points. Model identifiers, revisions, Fast native criterion cutoff and full-text aggregation match; '
          'the saved clean/merge historical replay gate reports zero score difference. Fast uses a linear axis. HC3 uses symlog with a linear region below 0.01, identified in the panel titles. '
          'The figure illustrates that unchanged score ordering can coexist with different threshold decisions; development targets do not guarantee corresponding test FPRs.'},
    'old_fig5': {'title':'Old Fig5 A | Historical first/full decisions', 'zh':'旧 Fig5 A · 历史首段与全文判定',
        'change':('历史 Qwen 案例版，展示范围待确认。' if not CONFIRMED else '按确认范围聚焦历史 Qwen 案例。') if MODE=='qwen' else '保留历史 Qwen/Mistral 对照。',
        'caption':FIG5_QWEN if MODE=='qwen' else previous_package.GROUPS['old_fig5']['caption']},
    'old_fig6': {'title':'Old Fig6 A | Transitions and edit intensity', 'zh':'旧 Fig6 A · 判定翻转与编辑强度',
        'change':'选定 A，图形保持不变。', 'caption':previous_package.GROUPS['old_fig6']['caption'].replace('In A, ', '').replace(
            'In B, all four transition counts are displayed and every row sums to 30; TP/FN refer to the clean and rewritten decisions in that order. ', '').replace(
            'A uses generator marker shapes and edit-category fills; B facets generators and uses edit-category marker shapes. ',
            'Generator identity uses marker shape and edit category uses marker fill. ')},
    'figA1': {'title':'FigA1 | Cohort size as rows', 'zh':'FigA1 · 上下对照两个样本规模',
        'change':'上排 30、下排 60；每格同时展示 Clean/v2b 的 Recall 与 AUROC。',
        'caption':'Nested Car-Free Cities cohort comparison with matched Qwen/Mistral generator composition. The top row contains 30 human essays and 30 AI essays per generator (60 AI total); '
          'the bottom row contains 60 human essays and 60 AI essays per generator (120 AI total). Each detector panel compares Clean and the new v2b rewrite on the horizontal axis. '
          'Open circles show recall at the unchanged development-frozen FPR05 threshold; filled squares show AUROC. All 32 original point estimates and confidence intervals are retained. '
          'Recall intervals are Wilson 95% intervals. AUROC intervals are the archived class-stratified percentile bootstrap 95% intervals (4,000 resamples, seed 0). '
          'The smaller view uses newly generated v2b rewrites for historical sources, not the old instruction control, and contains no legacy Gemma group. '
          'Abstention is 0/90 in each smaller-view cell and 0/180 in each expanded-view cell. The aligned rows permit a descriptive comparison of patterns; '
          'the overlapping cohorts are not independent replications and similar-looking patterns do not establish statistical equivalence.'},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def package():
    previous_package.OUT = HERE
    previous_package.RECORDS = RECORDS
    previous_package.embed_fonts()
    pdf = pymupdf.open()
    for key, meta in GROUPS.items():
        with pymupdf.open(HERE/key/'fig.pdf') as source:
            h = source[0].rect.height
            page = pdf.new_page(width=540, height=h+185)
            page.insert_font(fontname='Arimo', fontfile=str(FONTS/'Arimo-Regular.ttf'))
            page.insert_text((18, 23), meta['title'], fontsize=12, fontname='Arimo', color=(.13,.21,.28))
            page.show_pdf_page(pymupdf.Rect(18, 43, 522, 43+h), source, 0)
            box = pymupdf.Rect(22, 57+h, 518, page.rect.height-12)
            assert page.insert_textbox(box, meta['caption'], fontsize=8.5, fontname='Arimo', color=(.27,.33,.38)) >= 0, key
    pdf.save(HERE/'selected_figures_review.pdf',garbage=4,deflate=True)
    pdf.close()
    sections = []
    captions = ['# Figure captions', 'Uncertainty intervals are unchanged source intervals; notes remain outside the artwork.']
    for key, meta in GROUPS.items():
        sections.append(f'''<section id="{key}"><h2>{meta['zh']}</h2><p>{meta['change']}</p><article><button class="preview" onclick="zoom('{key}/fig.png','{meta['zh']}')" aria-label="放大 {meta['zh']}"><img src="{key}/fig.png" alt="{meta['zh']}"></button><footer><a href="{key}/fig.pdf">矢量 PDF</a><a href="{key}/fig.embedded.svg">可编辑 SVG</a><a href="{key}/fig.png">PNG 原图</a></footer></article><details><summary>图注</summary><p>{html.escape(meta['caption'])}</p></details></section>''')
        captions += ['## '+meta['title'], meta['caption']]
    nav = ''.join(f'<a href="#{k}">{m["zh"].split(" · ")[0]}</a>' for k,m in GROUPS.items())
    status = '旧 Fig5 的单一生成器展示范围待确认，其余已按选择调整。' if not CONFIRMED else '已按确认范围调整。'
    (HERE/'review.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>选定图件精修</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#213547;font-family:Arial,"PingFang SC",sans-serif}main{max-width:1260px;margin:auto;padding:28px}h1{font-size:25px;margin:0 0 14px}h2{font-size:20px;margin:0 0 12px}p{line-height:1.65;color:#5b6b78}section{margin:36px 0 44px}article{padding:18px;border:1px solid #d8e1e8;border-radius:8px;background:white}.preview{width:100%;display:block;background:white;cursor:zoom-in;padding:0;border:0}.preview img{display:block;width:100%;height:auto}footer,nav{display:flex;gap:20px;flex-wrap:wrap;font-size:14px}footer{border-top:1px solid #e7ebef;padding-top:14px;margin-top:12px}a{color:#177f7d}details{font-size:13px;margin-top:14px}summary{cursor:pointer}dialog{border:0;border-radius:8px;padding:16px;width:96vw;max-width:none;height:94vh;max-height:none}dialog::backdrop{background:#142737bc}.zoom-head{display:flex;justify-content:space-between;position:sticky;top:0;background:white;padding:0 8px 12px}.zoom-head button{padding:8px 16px;cursor:pointer;border:1px solid #a8b8c5;border-radius:5px;background:white}dialog img{display:block;margin:auto;max-width:100%;height:auto}
</style><main><header><h1>论文图件 · 选定版调整</h1><p>'''+status+''' 原始数据、旧稿和此前图版均保持不变。图件沿用旧编号，点击可放大。</p><nav><a href="selected_figures_review.pdf">带图注的矢量审阅版</a>'''+nav+'''</nav></header>'''+''.join(sections)+'''</main><dialog><div class="zoom-head"><strong id="zoom-label"></strong><button onclick="document.querySelector('dialog').close()">关闭</button></div><img id="zoom-image" alt="放大图"></dialog><script>function zoom(src,label){document.getElementById('zoom-image').src=src;document.getElementById('zoom-label').textContent=label;document.querySelector('dialog').showModal()}</script></html>''')
    (HERE/'captions.md').write_text('\n\n'.join(captions)+'\n')
    (HERE/'figure_intents.md').write_text('''# 每张图只承担一个核心比较

| 旧编号 | 核心比较 | 本轮取舍 |
|---|---|---|
| 1 | 开发集拟合的误报目标能否迁移到测试任务 | 保留选定 A |
| 2 | Default 与 Strict 的误报—召回取舍 | 仅删除显示中的 FPR05，不删除任何数据 |
| 3 | 不同检测器的排序能力怎样随改写条件变化 | A；纵轴从随机排序基准 0.5 起，不裁掉区间 |
| 4 | 同一批原始分数怎样被不同阈值切分 | 散点加三种冻结阈值，无箱线；历史分数上的事后参考线 |
| 5 | 指定历史样本的首段/全文阈值判定是否改变 | 生成器展示范围须明确；不作“只有 Qwen 受影响”的推广 |
| 6 | Lost/Recovered 与实际编辑强度 | 保留选定 A，不加更多状态信息 |
| A1 | 嵌套 30/60 样本的定性模式是否一致 | 样本规模放行、检测器放列，每格只比较 Clean/v2b 与两个指标；不宣称等价 |

不把置信区间重心当作点估计，不将 bootstrap 边界退化解释为总体确定性。
不把固定阈值下不翻转的结果解释为分数或 AUROC 没有变化。
''')


def audit():
    protected = json.loads((RECORDS/'protected_files_before.json').read_text())
    changed = [s for s,h in protected.items() if not (ROOT/s).is_file() or sha(ROOT/s)!=h]
    assert not changed, changed
    artists = json.loads((RECORDS/'artist_data_audit.json').read_text())['artists']
    expected = {'old_fig1':36, 'old_fig2':16, 'old_fig3':24, 'old_fig5':16 if MODE=='qwen' else 28, 'figA1':32}
    for key, count in expected.items():
        assert sum(a['figure']==key for a in artists)==count, key
    assert 'FPR05' not in (HERE/'old_fig2/fig.svg').read_text()
    fig4 = json.loads((RECORDS/'old_fig4_scores_and_thresholds.json').read_text())
    assert len(fig4['threshold_lines'])==12 and sum(len(r['scores']) for r in fig4['scores'])==240
    assert fig4['boxplot_artists']==0
    vector_checks=[]
    for path in sorted(HERE.glob('*/fig.pdf')):
        with pymupdf.open(path) as doc:
            assert len(doc)==1 and not doc[0].get_images()
            assert all(f[2]!='Type3' for f in doc[0].get_fonts(full=True))
        for fontref in PdfReader(path).pages[0]['/Resources']['/Font'].values():
            font=fontref.get_object()
            for descendant in font.get('/DescendantFonts',[font]):
                descriptor=descendant.get_object()['/FontDescriptor'].get_object()
                assert any(k in descriptor for k in ['/FontFile','/FontFile2','/FontFile3'])
        with Image.open(path.with_suffix('.png')) as image:
            assert image.width==2100 and round(image.info['dpi'][0])==300
        vector_checks.append({'path':str(path.relative_to(ROOT)),'raster_images':0,'fonts_embedded':True})
    with pymupdf.open(HERE/'selected_figures_review.pdf') as doc:
        assert len(doc)==7
        for i,page in enumerate(doc):
            assert not page.get_images()
            page.get_pixmap(dpi=100).save(RECORDS/f'review_page_{i+1}.png')
    write(RECORDS/'export_audit.json',{'status':'passed','figures':vector_checks,'pdf_pages':7})
    write(RECORDS/'protected_files_after.json',{'status':'passed','checked':len(protected),'changes':changed})
    MANIFEST.update({'status':'packaged_pending_visual_review','protected_files_checked':len(protected),
          'protected_file_changes':changed,'outputs':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
          for p in sorted(HERE.rglob('*')) if p.is_file()]})
    write(RECORDS/'manifest.json',MANIFEST)
    print('Packaged seven figure revisions; protected files unchanged:',len(protected))


if __name__ == '__main__':
    package()
    audit()
