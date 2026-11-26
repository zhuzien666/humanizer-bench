"""Record the user's Fig5 scope choice without replacing earlier review files."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys

import pymupdf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECORDS = ROOT / 'results/figure_redesign/20261123_selected_v2/confirmation'
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import package_selected as previous


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def main():
    assert previous.MODE == 'qwen'
    outputs = [HERE/'confirmed_review.html', HERE/'confirmed_captions.md', HERE/'selected_figures_confirmed.pdf']
    assert not any(path.exists() for path in outputs), 'Confirmation outputs are append-only'
    before = json.loads((RECORDS/'protected_files_before.json').read_text())
    figures = {str(path.relative_to(ROOT)):sha(path) for path in HERE.glob('*/fig.*')}
    opening = 'Historical Qwen case study of first-saved-chunk versus character-weighted full-text decisions.'
    confirmed_opening = 'Historical Qwen-only case study of first-saved-chunk versus character-weighted full-text decisions.'
    assert previous.GROUPS['old_fig5']['caption'].startswith(opening)
    previous.GROUPS['old_fig5']['caption'] = previous.GROUPS['old_fig5']['caption'].replace(opening, confirmed_opening, 1)

    old_html = (HERE/'review.html').read_text()
    replacements = {
        '旧 Fig5 的单一生成器展示范围待确认，其余已按选择调整。': '旧 Fig5 已确认仅展示历史 Qwen 案例，结论限定于该样本；其余沿用选定版本。',
        '历史 Qwen 案例版，展示范围待确认。': '已确认，仅展示历史 Qwen 案例；不推断其他生成器没有策略差异。',
        'selected_figures_review.pdf': 'selected_figures_confirmed.pdf',
        opening: confirmed_opening,
    }
    for old, new in replacements.items():
        assert old in old_html, old
        old_html = old_html.replace(old, new)
    assert '待确认' not in old_html and 'Qwen-only case study' in old_html
    (HERE/'confirmed_review.html').write_text(old_html)
    captions = (HERE/'captions.md').read_text()
    assert opening in captions
    (HERE/'confirmed_captions.md').write_text(captions.replace(opening, confirmed_opening, 1))

    document = pymupdf.open()
    for key, metadata in previous.GROUPS.items():
        with pymupdf.open(HERE/key/'fig.pdf') as source:
            height = source[0].rect.height
            page = document.new_page(width=540, height=height+185)
            page.insert_font(fontname='Arimo',fontfile=str(previous.FONTS/'Arimo-Regular.ttf'))
            page.insert_text((18,23),metadata['title'],fontsize=12,fontname='Arimo',color=(.13,.21,.28))
            page.show_pdf_page(pymupdf.Rect(18,43,522,43+height),source,0)
            caption_box = pymupdf.Rect(22,57+height,518,page.rect.height-12)
            assert page.insert_textbox(caption_box,metadata['caption'],fontsize=8.5,fontname='Arimo',color=(.27,.33,.38))>=0,key
    document.save(HERE/'selected_figures_confirmed.pdf',garbage=4,deflate=True)
    document.close()
    with pymupdf.open(HERE/'selected_figures_confirmed.pdf') as document:
        assert len(document)==7
        assert 'Historical Qwen-only case study' in document[4].get_text()
        assert 'not evidence that strategy effects are specific to Qwen' in document[4].get_text().replace('\n',' ')
        for page in document:
            assert not page.get_images()
            assert all(font[2]!='Type3' and document.extract_font(font[0])[3] for font in page.get_fonts(full=True))
        document[4].get_pixmap(dpi=150).save(RECORDS/'confirmed_fig5_caption_preview.png')
    changed = [path for path,digest in before.items() if not(ROOT/path).is_file() or sha(ROOT/path)!=digest]
    assert not changed,changed
    assert all(sha(ROOT/path)==digest for path,digest in figures.items())
    write_json(RECORDS/'confirmation_manifest.json',{
        'kind':'user_confirmed_figure_display_scope','status':'confirmed',
        'utc_timestamp':datetime.now(timezone.utc).isoformat(),
        'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'user_selection':'只画历史 Qwen，图注明确是限定范围的案例',
        'fig5_mode':'historical_qwen_only_case_study',
        'interpretation':'No claim that other generators have no first/full-text strategy effects.',
        'parent_manifest':{'path':'results/figure_redesign/20261123_selected_v2/manifest.json','sha256':sha(ROOT/'results/figure_redesign/20261123_selected_v2/manifest.json')},
        'figure_artwork_unchanged':True,'original_data_unchanged':True,'old_manuscripts_unchanged':True,
        'pre_confirmation_files_checked':len(before),'pre_confirmation_file_changes':changed,
        'pdf_pages':7,'pdf_plot_raster_images':0,'font_streams_embedded':True,
        'library_versions':{'pymupdf':importlib.metadata.version('pymupdf')},
        'outputs':[{'path':str(path.relative_to(ROOT)),'sha256':sha(path)} for path in outputs]})
    print('Confirmed historical Qwen-only Fig5 scope; no existing figure or prior file changed.')


if __name__ == '__main__':
    main()
