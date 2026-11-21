"""Typeset the fixed Markdown manuscript; no experiment or model execution."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from html import escape
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deps", help="Optional existing reportlab/Pillow/pypdf site-packages directory")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.deps:
        sys.path.insert(0, args.deps)
    from PIL import Image as PILImage
    from pypdf import PdfReader
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak

    source_dir = Path(__file__).resolve().parent
    in_repository_layout = source_dir.name == "zenodo" and source_dir.parent.name == "paper"
    root = source_dir.parents[1] if in_repository_layout else source_dir
    source = source_dir/"manuscript.md"
    output = args.output or root/("output/pdf/humanizer_bench_preprint.pdf" if in_repository_layout else "humanizer_bench_preprint.pdf")
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    report = {"kind": "zenodo_candidate_manuscript_render", "utc_timestamp": now.isoformat(),
              "status": "running", "source_sha256": sha(source), "renderer_sha256": sha(__file__),
              "python": sys.version, "dependencies": {n: importlib.metadata.version(n) for n in ("reportlab", "pypdf", "Pillow")},
              "git_commit": commit,
              "output": str(output), "author_metadata": "pending confirmation", "uploaded": False}
    try:
        parsed = subprocess.run(["pandoc", "--from", "markdown-implicit_figures", "--to", "json", str(source)],
                                capture_output=True, text=True, check=False)
        if parsed.returncode:
            raise RuntimeError(parsed.stderr)
        document = json.loads(parsed.stdout)
        body = ParagraphStyle("Body", fontName="Times-Roman", fontSize=10.8, leading=14.2,
                              alignment=TA_JUSTIFY, spaceAfter=7, splitLongWords=True)
        title = ParagraphStyle("Title", parent=body, fontName="Times-Bold", fontSize=20,
                               leading=24, alignment=TA_LEFT, spaceAfter=12)
        headings = {2: ParagraphStyle("Section", parent=body, fontName="Times-Bold", fontSize=13.2,
                                      leading=16.5, spaceBefore=13, spaceAfter=7, keepWithNext=True, alignment=TA_LEFT),
                    3: ParagraphStyle("Subsection", parent=body, fontName="Times-Bold", fontSize=11.2,
                                      leading=14.5, spaceBefore=9, spaceAfter=5, keepWithNext=True, alignment=TA_LEFT)}
        caption = ParagraphStyle("Caption", parent=body, fontSize=9.2, leading=11.8, alignment=TA_LEFT, spaceAfter=9)
        ref = ParagraphStyle("Reference", parent=body, fontSize=9.2, leading=12,
                             leftIndent=17, firstLineIndent=-17, alignment=TA_LEFT, spaceAfter=7)
        cell_style = ParagraphStyle("Cell", parent=body, fontSize=9, leading=11.5, alignment=TA_LEFT, spaceAfter=0)
        header_style = ParagraphStyle("CellHeader", parent=cell_style, fontName="Times-Bold")
        width = A4[0]-110

        def inline(items):
            pieces = []
            for item in items:
                kind, value = item["t"], item.get("c")
                if kind == "Str": pieces.append(escape(value))
                elif kind in ("Space", "SoftBreak"): pieces.append(" ")
                elif kind == "LineBreak": pieces.append("<br/>")
                elif kind == "Code": pieces.append('<font name="Courier" size="9">'+escape(value[1])+"</font>")
                elif kind in ("Strong", "Emph"):
                    tag = "b" if kind == "Strong" else "i"
                    pieces.append(f"<{tag}>"+inline(value)+f"</{tag}>")
                elif kind == "Link": pieces.append('<link href="'+escape(value[2][0], quote=True)+'" color="#194a70">'+inline(value[1])+"</link>")
                else: raise ValueError("Unsupported inline: "+kind)
            return "".join(pieces)

        def cell_text(cell):
            return "<br/>".join(inline(b["c"]) for b in cell[4] if b["t"] in ("Para", "Plain"))

        story, in_references = [], False
        for block in document["blocks"]:
            kind, value = block["t"], block.get("c")
            if kind == "Header":
                text = inline(value[2]);in_references = text == "References"
                if text.startswith("Appendix "): story.append(PageBreak())
                story.append(Paragraph(text, title if value[0] == 1 else headings[value[0]]))
            elif kind in ("Para", "Plain"):
                if len(value) == 1 and value[0]["t"] == "Image":
                    image = value[0]["c"];path = source_dir/image[2][0]
                    with PILImage.open(path) as im: iw, ih = im.size
                    story.append(KeepTogether([Spacer(1, 5), Image(str(path), width=width, height=width*ih/iw),
                                               Paragraph(inline(image[1]), caption)]))
                else:
                    text = inline(value)
                    style = ref if in_references else caption if text.startswith("<b>Table ") else body
                    story.append(Paragraph(text, style))
            elif kind == "Table":
                rows = [*value[3][1]]
                for group in value[4]: rows.extend(group[2]+group[3])
                data = [[Paragraph(cell_text(c), header_style if i == 0 else cell_style)
                         for c in row[1]] for i, row in enumerate(rows)]
                n = len(data[0])
                weights = {7: [55, 50, 50, 78, 78, 49, 60], 6: [47, 48, 67, 58, 115, 95], 2: [42, 398]}[n]
                table = Table(data, colWidths=[width*w/sum(weights) for w in weights], repeatRows=1, hAlign="LEFT")
                table.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "TOP"),
                    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#eef2f5")),
                    ("LINEABOVE", (0,0), (-1,0), .8, colors.black),
                    ("LINEBELOW", (0,0), (-1,0), .5, colors.HexColor("#777777")),
                    ("LINEBELOW", (0,-1), (-1,-1), .8, colors.black),
                    ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
                    ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
                story.extend([Spacer(1, 3), table, Spacer(1, 7)])
            else: raise ValueError("Unsupported block: "+kind)

        def page(canvas, doc):
            canvas.saveState()
            canvas.setFont("Times-Roman", 8)
            canvas.setFillColor(colors.HexColor("#555555"))
            if doc.page > 1:
                canvas.drawString(55, A4[1]-32, "humanizer-bench | Software preprint manuscript")
            canvas.drawString(55, 30, "Prepared manuscript - author information pending confirmation")
            canvas.drawRightString(A4[0]-55, 30, str(doc.page))
            canvas.restoreState()

        doc = SimpleDocTemplate(str(output), pagesize=A4, leftMargin=55, rightMargin=55,
                                topMargin=52, bottomMargin=49,
                                title="humanizer-bench: Auditable evaluation of human-AI text detection",
                                author="Author information pending confirmation", subject="Locally prepared software preprint; not uploaded")
        doc.build(story, onFirstPage=page, onLaterPages=page)
        reader = PdfReader(output)
        texts = [p.extract_text() or "" for p in reader.pages]
        if any(not t.strip() for t in texts): raise ValueError("Blank PDF page")
        report.update(status="completed", pdf_sha256=sha(output), pages=len(texts),
                      words_whitespace=len(source.read_text().split()),
                      extracted_page_characters=[len(t) for t in texts],
                      figure_sha256=sha(source_dir/"figures/essay_rates.png"), visual_qa_completed=False)
    except Exception as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
    report["wall_clock_seconds"] = time.perf_counter()-clock
    path = root/now.strftime("results/zenodo_preprint_render_%Y%m%d-%H%M%S.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(path)
    if report["status"] != "completed": raise RuntimeError(report["error"]["message"])
    print(output)


if __name__ == "__main__":
    main()
