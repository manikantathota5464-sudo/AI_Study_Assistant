"""
services/export_service.py - Real multi-format study notes exporter:
    - PDF  (ReportLab with styled headings, tables, embedded PNG diagrams/charts, Page X of Y)
    - DOCX (python-docx with headings, tables, embedded PNG diagrams/charts, page number field)
    - TXT  (clean readable plain text)
    - MD   (clean Markdown)
"""

import io
from datetime import datetime
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from services.visuals_service import (
    render_chart_png,
    render_flowchart_png,
    render_mind_map_png,
)


def _safe_str(val: object) -> str:
    return str(val or "").strip()


def _safe_xml(val: object) -> str:
    return escape(_safe_str(val))


def build_note_markdown(data: dict, subject: str = "", topic: str = "") -> str:
    """Format a rich Smart Notes JSON dictionary into clean Markdown."""
    title = _safe_str(data.get("title")) or topic or "Study Notes"
    lines = [f"# {title}"]
    meta = []
    if subject:
        meta.append(f"**Subject:** {subject}")
    if topic:
        meta.append(f"**Topic:** {topic}")
    meta.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(" | ".join(meta))

    if data.get("overview"):
        lines.append(f"\n## Overview\n{data['overview']}")

    sections = data.get("sections") or []
    for sec in sections:
        if isinstance(sec, dict):
            lines.append(f"\n## {sec.get('heading', 'Section')}")
            if sec.get("explanation"):
                lines.append(str(sec["explanation"]))
            for pt in sec.get("bullet_points") or []:
                lines.append(f"- {pt}")

    defs = data.get("definitions") or []
    if defs:
        lines.append("\n## Important Definitions")
        for item in defs:
            if isinstance(item, dict) and item.get("term"):
                lines.append(f"- **{item['term']}:** {item.get('definition', '')}")
            else:
                lines.append(f"- {item}")

    key_points = data.get("key_points") or []
    if key_points:
        lines.append("\n## Key Points")
        for pt in key_points:
            lines.append(f"- {pt}")

    examples = data.get("examples") or []
    if examples:
        lines.append("\n## Real-World Examples")
        for ex in examples:
            lines.append(f"- {ex}")

    formulas = data.get("formulas") or []
    if formulas:
        lines.append("\n## Formulas & Equations")
        for f in formulas:
            if isinstance(f, dict):
                lines.append(f"- **{f.get('name', 'Formula')}:** `{f.get('equation', '')}` — {f.get('description', '')}")
            else:
                lines.append(f"- `{f}`")

    comp = data.get("comparison_table") or {}
    headers = comp.get("headers") or []
    rows = comp.get("rows") or []
    if isinstance(headers, list) and headers and isinstance(rows, list) and rows:
        lines.append(f"\n## {comp.get('title') or 'Comparison Table'}")
        lines.append("| " + " | ".join(str(h).replace("|", "\\|") for h in headers) + " |")
        lines.append("| " + " | ".join("---" for _ in headers) + " |")
        for row in rows:
            if isinstance(row, list):
                padded = (row + [""] * len(headers))[: len(headers)]
                lines.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in padded) + " |")

    flow_steps = data.get("flowchart_steps") or []
    if flow_steps:
        lines.append("\n## Process Flowchart Steps")
        for idx, step in enumerate(flow_steps, 1):
            lines.append(f"{idx}. {step}")

    exam_qs = data.get("exam_questions") or []
    if exam_qs:
        lines.append("\n## Important Exam Questions")
        for idx, q in enumerate(exam_qs, 1):
            if isinstance(q, dict):
                lines.append(f"**{idx}. {q.get('question', '')}**")
                if q.get("answer_hint"):
                    lines.append(f"   *Hint/Key:* {q['answer_hint']}")
            else:
                lines.append(f"{idx}. {q}")

    quick = data.get("quick_recap") or data.get("quick_revision") or ""
    if quick:
        lines.append(f"\n## Quick Revision\n{quick}")

    return "\n".join(lines)


def build_note_txt(data: dict, subject: str = "", topic: str = "") -> bytes:
    """Export Smart Notes as clean UTF-8 plain text bytes."""
    md = build_note_markdown(data, subject=subject, topic=topic)
    # Remove simple Markdown symbols for crisp plain text reading
    clean_lines = []
    for line in md.splitlines():
        line = line.replace("**", "").replace("`", "")
        if line.startswith("# "):
            title = line[2:].upper()
            clean_lines.append(title)
            clean_lines.append("=" * len(title))
        elif line.startswith("## "):
            sub = line[3:]
            clean_lines.append("\n" + sub)
            clean_lines.append("-" * len(sub))
        else:
            clean_lines.append(line)
    return ("\n".join(clean_lines) + "\n").encode("utf-8")


def _generate_note_visual_pngs(data: dict, topic: str) -> dict[str, bytes]:
    """Generate PNG diagrams & chart bytes to embed in UI, PDF, and DOCX."""
    images: dict[str, bytes] = {}
    flow_steps = data.get("flowchart_steps") or []
    if isinstance(flow_steps, list) and len(flow_steps) >= 2:
        images["flowchart"] = render_flowchart_png(f"Flowchart: {data.get('title', topic)}", flow_steps)

    branches = data.get("mind_map") or []
    if isinstance(branches, list) and branches:
        images["mind_map"] = render_mind_map_png(data.get("title", topic), branches)

    chart_data = data.get("chart_data") or {}
    if isinstance(chart_data, dict) and chart_data.get("labels") and chart_data.get("values"):
        images["chart"] = render_chart_png(chart_data)

    return images


class _NumberedCanvas(canvas.Canvas):
    """ReportLab canvas that adds clean footer with 'Page X of Y' numbering."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(num_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, page_count: int):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(0.75 * inch, 0.42 * inch, "Generated by AI Study Assistant")
        self.drawRightString(
            A4[0] - 0.75 * inch,
            0.42 * inch,
            f"Page {self._pageNumber} of {page_count}",
        )
        self.restoreState()


def build_note_pdf(data: dict, subject: str = "", topic: str = "", visual_pngs: dict[str, bytes] | None = None) -> bytes:
    """Create a professionally formatted PDF document with diagrams, charts, tables, and page numbers."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=0.72 * inch,
        rightMargin=0.72 * inch,
        topMargin=0.68 * inch,
        bottomMargin=0.72 * inch,
        title=_safe_str(data.get("title") or topic or "Study Notes"),
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle", parent=styles["Title"], fontSize=20, textColor=colors.HexColor("#1E293B"), spaceAfter=6, alignment=0
    )
    meta_style = ParagraphStyle(
        "DocMeta", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#64748B"), spaceAfter=14
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#4338CA"), spaceBefore=12, spaceAfter=5
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=10, leading=14.2, textColor=colors.HexColor("#0F172A"), spaceAfter=5
    )
    bullet_style = ParagraphStyle(
        "Bullet", parent=body_style, leftIndent=16, firstLineIndent=-8, spaceAfter=3
    )

    story = []
    title_text = _safe_str(data.get("title")) or topic or "Study Notes"
    story.append(Paragraph(_safe_xml(title_text), title_style))
    meta_parts = []
    if subject:
        meta_parts.append(f"Subject: {_safe_xml(subject)}")
    if topic:
        meta_parts.append(f"Topic: {_safe_xml(topic)}")
    meta_parts.append(f"Date: {datetime.now().strftime('%B %d, %Y')}")
    story.append(Paragraph(" &nbsp;|&nbsp; ".join(meta_parts), meta_style))

    # Colored accent rule
    rule = Table([[""]], colWidths=[doc.width], rowHeights=[2.5])
    rule.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#4F46E5"))]))
    story.append(rule)
    story.append(Spacer(1, 10))

    if data.get("overview"):
        story.append(Paragraph("Overview", h2_style))
        story.append(Paragraph(_safe_xml(data["overview"]), body_style))

    for sec in data.get("sections") or []:
        if isinstance(sec, dict):
            story.append(Paragraph(_safe_xml(sec.get("heading", "Section")), h2_style))
            if sec.get("explanation"):
                story.append(Paragraph(_safe_xml(sec["explanation"]), body_style))
            for pt in sec.get("bullet_points") or []:
                story.append(Paragraph(f"&bull;&nbsp; {_safe_xml(pt)}", bullet_style))

    defs = data.get("definitions") or []
    if defs:
        story.append(Paragraph("Important Definitions", h2_style))
        for item in defs:
            if isinstance(item, dict) and item.get("term"):
                story.append(Paragraph(f"&bull;&nbsp; <b>{_safe_xml(item['term'])}:</b> {_safe_xml(item.get('definition', ''))}", bullet_style))
            else:
                story.append(Paragraph(f"&bull;&nbsp; {_safe_xml(item)}", bullet_style))

    key_points = data.get("key_points") or []
    if key_points:
        story.append(Paragraph("Key Points", h2_style))
        for pt in key_points:
            story.append(Paragraph(f"&bull;&nbsp; {_safe_xml(pt)}", bullet_style))

    examples = data.get("examples") or []
    if examples:
        story.append(Paragraph("Real-World Examples", h2_style))
        for ex in examples:
            story.append(Paragraph(f"&bull;&nbsp; {_safe_xml(ex)}", bullet_style))

    formulas = data.get("formulas") or []
    if formulas:
        story.append(Paragraph("Formulas &amp; Equations", h2_style))
        for f in formulas:
            if isinstance(f, dict):
                story.append(Paragraph(f"&bull;&nbsp; <b>{_safe_xml(f.get('name', 'Formula'))}:</b> <font face='Courier'>{_safe_xml(f.get('equation', ''))}</font> — {_safe_xml(f.get('description', ''))}", bullet_style))
            else:
                story.append(Paragraph(f"&bull;&nbsp; <font face='Courier'>{_safe_xml(f)}</font>", bullet_style))

    comp = data.get("comparison_table") or {}
    headers = comp.get("headers") or []
    rows = comp.get("rows") or []
    if isinstance(headers, list) and headers and isinstance(rows, list) and rows:
        story.append(Paragraph(_safe_xml(comp.get("title") or "Comparison Table"), h2_style))
        table_data = [[Paragraph(f"<b>{_safe_xml(h)}</b>", body_style) for h in headers]]
        for row in rows:
            if isinstance(row, list):
                padded = (row + [""] * len(headers))[: len(headers)]
                table_data.append([Paragraph(_safe_xml(c), body_style) for c in padded])
        col_w = doc.width / max(len(headers), 1)
        tbl = Table(table_data, colWidths=[col_w] * len(headers), repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF2FF")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 8))

    # Embed real PNG diagrams & charts
    pngs = visual_pngs if visual_pngs is not None else _generate_note_visual_pngs(data, topic)
    for key, label in [("flowchart", "Process Flowchart"), ("mind_map", "Concept Mind Map"), ("chart", "Educational Chart")]:
        img_bytes = pngs.get(key)
        if img_bytes:
            story.append(Paragraph(label, h2_style))
            img_stream = io.BytesIO(img_bytes)
            rl_img = RLImage(img_stream, width=doc.width * 0.96, height=doc.width * 0.56, kind="proportional")
            story.append(rl_img)
            story.append(Spacer(1, 8))

    exam_qs = data.get("exam_questions") or []
    if exam_qs:
        story.append(Paragraph("Important Exam Questions", h2_style))
        for idx, q in enumerate(exam_qs, 1):
            if isinstance(q, dict):
                story.append(Paragraph(f"<b>{idx}. {_safe_xml(q.get('question', ''))}</b>", body_style))
                if q.get("answer_hint"):
                    story.append(Paragraph(f"<i>Hint: {_safe_xml(q['answer_hint'])}</i>", bullet_style))
            else:
                story.append(Paragraph(f"{idx}. {_safe_xml(q)}", body_style))

    quick = data.get("quick_recap") or data.get("quick_revision") or ""
    if quick:
        story.append(Paragraph("Quick Revision", h2_style))
        recap_box = Table([[Paragraph(_safe_xml(quick), body_style)]], colWidths=[doc.width])
        recap_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0FDF4")),
                    ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#86EFAC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        story.append(recap_box)

    doc.build(story, canvasmaker=_NumberedCanvas)
    return buf.getvalue()


def _add_docx_page_number(paragraph) -> None:
    """Insert a real Word PAGE field inside the footer."""
    run = paragraph.add_run("Page ")
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(100, 116, 139)

    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "separate")
    fld_char3 = OxmlElement("w:fldChar")
    fld_char3.set(qn("w:fldCharType"), "end")

    r = paragraph.add_run()
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(100, 116, 139)
    r._r.extend([fld_char1, instr_text, fld_char2, fld_char3])


def build_note_docx(data: dict, subject: str = "", topic: str = "", visual_pngs: dict[str, bytes] | None = None) -> bytes:
    """Create a professionally formatted DOCX file with headings, tables, charts, diagrams, and page numbers."""
    doc = Document()

    title_text = _safe_str(data.get("title")) or topic or "Study Notes"
    title_p = doc.add_heading(title_text, level=0)
    for run in title_p.runs:
        run.font.color.rgb = RGBColor(30, 41, 59)

    meta_p = doc.add_paragraph(
        f"Subject: {subject or 'General'}  |  Topic: {topic or title_text}  |  Generated: {datetime.now().strftime('%B %d, %Y')}"
    )
    for run in meta_p.runs:
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(100, 116, 139)

    # Footer with page number
    footer = doc.sections[0].footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _add_docx_page_number(fp)

    if data.get("overview"):
        doc.add_heading("Overview", level=1)
        doc.add_paragraph(_safe_str(data["overview"]))

    for sec in data.get("sections") or []:
        if isinstance(sec, dict):
            doc.add_heading(_safe_str(sec.get("heading", "Section")), level=1)
            if sec.get("explanation"):
                doc.add_paragraph(_safe_str(sec["explanation"]))
            for pt in sec.get("bullet_points") or []:
                doc.add_paragraph(_safe_str(pt), style="List Bullet")

    defs = data.get("definitions") or []
    if defs:
        doc.add_heading("Important Definitions", level=1)
        for item in defs:
            p = doc.add_paragraph(style="List Bullet")
            if isinstance(item, dict) and item.get("term"):
                p.add_run(f"{item['term']}: ").bold = True
                p.add_run(_safe_str(item.get("definition", "")))
            else:
                p.add_run(_safe_str(item))

    key_points = data.get("key_points") or []
    if key_points:
        doc.add_heading("Key Points", level=1)
        for pt in key_points:
            doc.add_paragraph(_safe_str(pt), style="List Bullet")

    examples = data.get("examples") or []
    if examples:
        doc.add_heading("Real-World Examples", level=1)
        for ex in examples:
            doc.add_paragraph(_safe_str(ex), style="List Bullet")

    formulas = data.get("formulas") or []
    if formulas:
        doc.add_heading("Formulas & Equations", level=1)
        for f in formulas:
            p = doc.add_paragraph(style="List Bullet")
            if isinstance(f, dict):
                p.add_run(f"{f.get('name', 'Formula')}: ").bold = True
                eq_run = p.add_run(_safe_str(f.get("equation", "")))
                eq_run.font.name = "Courier New"
                if f.get("description"):
                    p.add_run(f" — {f['description']}")
            else:
                p.add_run(_safe_str(f)).font.name = "Courier New"

    comp = data.get("comparison_table") or {}
    headers = comp.get("headers") or []
    rows = comp.get("rows") or []
    if isinstance(headers, list) and headers and isinstance(rows, list) and rows:
        doc.add_heading(_safe_str(comp.get("title") or "Comparison Table"), level=1)
        table = doc.add_table(rows=1, cols=len(headers))
        table.style = "Light Grid Accent 1"
        for i, h in enumerate(headers):
            table.rows[0].cells[i].text = _safe_str(h)
        for row in rows:
            if isinstance(row, list):
                cells = table.add_row().cells
                padded = (row + [""] * len(headers))[: len(headers)]
                for i, c in enumerate(padded):
                    cells[i].text = _safe_str(c)

    pngs = visual_pngs if visual_pngs is not None else _generate_note_visual_pngs(data, topic)
    for key, label in [("flowchart", "Process Flowchart"), ("mind_map", "Concept Mind Map"), ("chart", "Educational Chart")]:
        img_bytes = pngs.get(key)
        if img_bytes:
            doc.add_heading(label, level=1)
            doc.add_picture(io.BytesIO(img_bytes), width=Inches(6.2))

    exam_qs = data.get("exam_questions") or []
    if exam_qs:
        doc.add_heading("Important Exam Questions", level=1)
        for idx, q in enumerate(exam_qs, 1):
            p = doc.add_paragraph()
            if isinstance(q, dict):
                p.add_run(f"{idx}. {_safe_str(q.get('question', ''))}").bold = True
                if q.get("answer_hint"):
                    hint = doc.add_paragraph(f"Hint: {_safe_str(q['answer_hint'])}")
                    hint.runs[0].italic = True
            else:
                p.add_run(f"{idx}. {_safe_str(q)}")

    quick = data.get("quick_recap") or data.get("quick_revision") or ""
    if quick:
        doc.add_heading("Quick Revision", level=1)
        doc.add_paragraph(_safe_str(quick))

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
