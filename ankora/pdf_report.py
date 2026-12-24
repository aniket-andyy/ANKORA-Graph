"""A4 result PDFs built with ReportLab."""
from datetime import date
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from . import analytics, charts, config

# DejaVu ships with Matplotlib, so it exists on every machine that runs this app.
_FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("Body", str(_FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Bold", str(_FONTS / "DejaVuSans-Bold.ttf")))

ACCENT = colors.HexColor("#C85400")
WIDTH = A4[0] - 28 * mm
TITLE = ParagraphStyle("t", fontName="Bold", fontSize=19, leading=23, alignment=1)
SUB = ParagraphStyle("s", fontName="Body", fontSize=10, leading=14, alignment=1, textColor=ACCENT)
HEAD = ParagraphStyle("h", fontName="Bold", fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4,
                      textColor=ACCENT, keepWithNext=True)
BODY = ParagraphStyle("b", fontName="Body", fontSize=10, leading=14)
CELL = ParagraphStyle("c", fontName="Body", fontSize=8, leading=10, alignment=1)
CELL_B = ParagraphStyle("cb", parent=CELL, fontName="Bold")

KINDS = {"individual": "Student Result Report", "complete": "Complete Performance Report",
         "graph": "Performance Graph"}


def P(text, style=BODY):
    return Paragraph(escape(str(text)), style)


def _table(rows, widths):
    data = [[P(c, CELL_B if r == 0 else CELL) for c in row] for r, row in enumerate(rows)]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8B8B8")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FDEBDD")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return table


def _marks_tables(p, stats, bands):
    """At most four examinations per table so columns stay readable on A4."""
    blocks = []
    for start in range(0, len(p.exams), 4):
        group = p.exams[start:start + 4]
        rows = [["Subject"] + [f"{e.name} ({e.date})" if e.date else e.name for e in group]]
        for s in p.subjects:
            row = [s.name]
            for e in group:
                m = p.mark(e.id, s.id)
                row.append({"": "—", "AB": "Absent", "NA": "N/A"}.get(m.value, f"{m.value} / {m.max:g}"))
            rows.append(row)
        results = {r["exam"]: r for r in stats["exams"]}
        rows.append(["Total"] + [f"{results[e.name]['obtained']:g} / {results[e.name]['maximum']:g}"
                                 for e in group])
        pct = [results[e.name]["percentage"] for e in group]
        rows.append(["Percentage"] + ["—" if v is None else f"{v}%" for v in pct])
        if bands:
            rows.append(["Grade"] + [analytics.grade_for(v, bands) or "—" for v in pct])
        first = 42 * mm
        blocks += [_table(rows, [first] + [(WIDTH - first) / len(group)] * len(group)), Spacer(1, 6)]
    return blocks


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(14 * mm, 9 * mm, config.FOOTER)
    canvas.drawString(14 * mm, 5 * mm, f"{config.SCHOOL}, {config.ADDRESS}")
    canvas.drawRightString(A4[0] - 14 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _image(data: bytes, max_w: float, max_h: float) -> Image:
    w, h = ImageReader(BytesIO(data)).getSize()
    scale = min(max_w / w, max_h / h)
    return Image(BytesIO(data), width=w * scale, height=h * scale)


def _letterhead():
    """School logo, name and contact details at the top of every report."""
    details = [P(config.SCHOOL, TITLE), P(config.ADDRESS, CELL),
               P(f"Website: {config.WEBSITE}  |  Email: {config.EMAIL}", CELL),
               P(f"Contact: {config.PHONE}", CELL)]
    logo = _image(config.LOGO.read_bytes(), 24 * mm, 24 * mm) if config.LOGO.is_file() else ""
    side = 27 * mm  # equal columns on both sides keep the text centred
    table = Table([[logo, details, ""]], colWidths=[side, WIDTH - 2 * side, side])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("LINEBELOW", (0, 0), (-1, 0), 1.2, ACCENT)]))
    return table


def build_pdf(p, stats, kind="individual", remarks=None, bands=None, photo=None, visible=None) -> bytes:
    """`remarks` must be the teacher-approved dict, or None to leave remarks out."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=12 * mm, bottomMargin=16 * mm,
                            title=f"{KINDS[kind]} - {p.student.name}", author=config.APP)
    st = p.student
    story = []
    story += [_letterhead(), P(KINDS[kind], SUB), Spacer(1, 6)]

    identity = [[P("Student", CELL_B), P(st.name, CELL), P("Roll No.", CELL_B), P(st.roll, CELL)],
                [P("Class / Section", CELL_B), P(f"{st.class_name} / {st.section}", CELL),
                 P("Session", CELL_B), P(st.session, CELL)]]
    info = Table(identity, colWidths=[30 * mm, 55 * mm, 25 * mm, 42 * mm] if photo else
                 [32 * mm, 70 * mm, 28 * mm, WIDTH - 130 * mm])
    info.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8B8B8")),
                              ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    if photo:
        info = Table([[info, _image(photo, 24 * mm, 28 * mm)]], colWidths=[WIDTH - 28 * mm, 28 * mm])
    story.append(info)

    if stats["missing"]:
        story.append(P(f"PROVISIONAL: {len(stats['missing'])} mark(s) not entered.", HEAD))
    if kind != "graph":
        story.append(P("Subject-wise marks", HEAD))
        story += _marks_tables(p, stats, bands)
        overall = stats["overall_percentage"]
        line = f"Grand total: {stats['total_obtained']:g} / {stats['total_maximum']:g}"
        if overall is not None:
            line += f"   |   Percentage: {overall}%"
            if grade := analytics.grade_for(overall, bands):
                line += f"   |   Grade: {grade}"
        story.append(P(line, ParagraphStyle("total", parent=BODY, fontName="Bold")))

    story.append(KeepTogether([P("Performance graph", HEAD),
                               _image(charts.graph_png(stats, visible), WIDTH, (68 if kind == "individual" else 105) * mm)]))

    if kind == "complete" and stats["subjects"]:
        rows = [["Subject", "Average %", "Latest %", "Change", "Trend", "Next target %"]]
        rows += [[s["subject"], s["average"], s["latest"], "—" if s["change"] is None else f"{s['change']:+}",
                  s["trend"], s["next_target"]] for s in stats["subjects"]]
        story += [P("Subject analysis", HEAD), _table(rows, [42 * mm] + [(WIDTH - 42 * mm) / 5] * 5),
                  P("Observations", HEAD)]
        story += [P("• " + line) for line in analytics.observations(stats)]

    if remarks and kind != "graph":
        keys = ["teacher_remarks", "parent_remarks"]
        if kind == "complete":
            keys = list(remarks)
        for key in keys:
            value = remarks[key]
            text = "; ".join(value) if isinstance(value, list) else value
            story += [P(key.replace("_", " ").title(), HEAD), P(text)]

    if kind != "graph":
        signatures = Table([[P("_______________________", CELL), P("_______________________", CELL)],
                            [P("Teacher Signature", CELL), P("Principal Signature", CELL)]],
                           colWidths=[WIDTH / 2] * 2)
        story.append(KeepTogether([Spacer(1, 24), signatures]))
    story.append(KeepTogether([Spacer(1, 10),
                               P(f"Generated on {date.today():%d %B %Y}  |  {config.CREDIT}", SUB)]))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
