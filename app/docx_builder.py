from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Noto Naskh Arabic"
HEAD_FONT = "Noto Kufi Arabic"
TEAL = "1499A7"
DARK_TEAL = "0B7285"
GREEN = "1B9C5A"
RED = "C62828"
BLUE = "1565C0"
ORANGE = "F2A900"
PURPLE = "7B1FA2"
DARK = "263238"
LIGHT = "F7FBFC"
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar_num(n: int | str) -> str:
    return str(n).translate(AR_DIGITS)


def set_rtl(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    bidi = pPr.find(qn("w:bidi"))
    if bidi is None:
        bidi = OxmlElement("w:bidi")
        pPr.append(bidi)
    bidi.set(qn("w:val"), "1")


def set_run_style(run, bold=False, size=11, color=DARK, font=FONT):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    run.font.name = font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for key in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{key}"), font)
    rtl = rPr.find(qn("w:rtl"))
    if rtl is None:
        rtl = OxmlElement("w:rtl")
        rPr.append(rtl)
    rtl.set(qn("w:val"), "1")
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    lang.set(qn("w:bidi"), "ar-SA")


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.append(shd)
    shd.set(qn("w:fill"), fill)


def border(cell, color="B0BEC5", sz=4):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = tcPr.first_child_found_in("w:tcBorders")
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge in ("top", "left", "bottom", "right"):
        tag = f"w:{edge}"
        element = tcBorders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            tcBorders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(sz))
        element.set(qn("w:color"), color)


def p(doc, text="", bold=False, size=11, color=DARK, align=WD_ALIGN_PARAGRAPH.RIGHT, font=FONT, after=2, before=0):
    para = doc.add_paragraph()
    set_rtl(para)
    para.alignment = align
    para.paragraph_format.space_after = Pt(after)
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.line_spacing = 1.0
    if text:
        r = para.add_run(text)
        set_run_style(r, bold=bold, size=size, color=color, font=font)
    return para


def heading(doc, text, color=TEAL):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    shade(cell, color)
    border(cell, color=color, sz=8)
    cell.text = ""
    para = cell.paragraphs[0]
    set_rtl(para)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = para.add_run(text)
    set_run_style(r, bold=True, size=14, color="FFFFFF", font=HEAD_FONT)
    p(doc, "", after=1)


def bullet_box(doc, title, lines: List[str], accent=TEAL, fill="FFFFFF", numbered=False):
    if not lines:
        return
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    h = tbl.cell(0, 0)
    b = tbl.cell(1, 0)
    shade(h, accent)
    shade(b, fill)
    border(h, color=accent, sz=8)
    border(b, color=accent, sz=6)
    h.text = ""
    hp = h.paragraphs[0]
    set_rtl(hp)
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = hp.add_run(title)
    set_run_style(hr, bold=True, size=11.5, color="FFFFFF", font=HEAD_FONT)
    b.text = ""
    for i, line in enumerate(lines, 1):
        para = b.add_paragraph()
        set_rtl(para)
        para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        prefix = f"\u200f{ar_num(i)}- " if numbered else "• "
        r = para.add_run(prefix + str(line))
        set_run_style(r, size=10.2, color=DARK, font=FONT)
    p(doc, "", after=1)


def simple_table(doc, headers: List[str], rows: List[List[Any]], header_color=TEAL):
    if not rows:
        return
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        shade(cell, header_color)
        border(cell, color=header_color, sz=6)
        cell.text = ""
        para = cell.paragraphs[0]
        set_rtl(para)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = para.add_run(str(h))
        set_run_style(r, bold=True, size=9.5, color="FFFFFF", font=HEAD_FONT)
    for row_idx, row in enumerate(rows):
        cells = tbl.add_row().cells
        for i, value in enumerate(row):
            cell = cells[i]
            shade(cell, "FFFFFF" if row_idx % 2 == 0 else LIGHT)
            border(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell.text = ""
            para = cell.paragraphs[0]
            set_rtl(para)
            para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            r = para.add_run(str(value))
            set_run_style(r, size=9.3, color=DARK, font=FONT)
    tblPr = tbl._tbl.tblPr
    bidi = tblPr.find(qn("w:bidiVisual"))
    if bidi is None:
        bidi = OxmlElement("w:bidiVisual")
        tblPr.append(bidi)
    bidi.set(qn("w:val"), "1")
    p(doc, "", after=1)


def build_summary_docx(data: Dict[str, Any], out_path: str | Path) -> Path:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.0)
    sec.bottom_margin = Cm(1.0)
    sec.left_margin = Cm(1.15)
    sec.right_margin = Cm(1.15)
    sectPr = sec._sectPr
    bidi_sec = sectPr.find(qn("w:bidi"))
    if bidi_sec is None:
        bidi_sec = OxmlElement("w:bidi")
        sectPr.append(bidi_sec)
    bidi_sec.set(qn("w:val"), "1")

    doc.styles["Normal"].font.name = FONT
    doc.styles["Normal"].font.size = Pt(10.5)

    cover = data.get("cover", {})
    title = cover.get("title") or data.get("title") or "مساعد الطالب"
    subject = cover.get("subject") or data.get("subject") or "المادة الدراسية"
    grade = cover.get("grade") or data.get("grade") or "الصف"
    term = cover.get("term") or data.get("term") or "الفصل الدراسي"
    unit = cover.get("unit") or data.get("unit") or "الوحدة"

    p(doc, "شعار تعليمي عام          مساعد الطالب", bold=True, size=13, color=TEAL, align=WD_ALIGN_PARAGRAPH.CENTER, font=HEAD_FONT, after=8)
    p(doc, title, bold=True, size=24, color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, font=HEAD_FONT)
    p(doc, subject, bold=True, size=18, color=GREEN, align=WD_ALIGN_PARAGRAPH.CENTER, font=HEAD_FONT)
    p(doc, f"{grade} - {term}", bold=True, size=13, color=DARK_TEAL, align=WD_ALIGN_PARAGRAPH.CENTER, font=HEAD_FONT, after=8)
    simple_table(doc, ["البند", "المعلومة"], [
        ["المقرر", subject], ["الصف", grade], ["الفصل", term], ["الوحدة", unit],
        ["المستفيد", cover.get("beneficiary", "الطالب")], ["الوقت المتوقع", cover.get("expected_time", "20 دقيقة للمراجعة")],
        ["إعداد", cover.get("prepared_by", "مساعد الطالب - نسخة تدريبية")],
    ], header_color=DARK_TEAL)
    p(doc, "هذا الملف ملخص تدريبي للمراجعة السريعة، ولا يغني عن قراءة الكتاب المدرسي.", size=9.5, color="607D8B", align=WD_ALIGN_PARAGRAPH.CENTER)

    doc.add_page_break()
    heading(doc, "صفحة الترحيب والتعليمات")
    welcome = data.get("welcome", {})
    p(doc, welcome.get("title", "مرحبًا يا بطل، أنا صديقك ناجح"), bold=True, size=15, color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, font=HEAD_FONT)
    p(doc, welcome.get("intro", "سنراجع هذه المادة بطريقة سهلة وممتعة تساعدك على الفهم قبل الحفظ."), size=11.2)
    bullet_box(doc, "قبل أن نبدأ", welcome.get("instructions", [
        "اجلس في مكان هادئ.", "ابتعد عن المشتتات.", "اقرأ الملخص أكثر من مرة.", "حل الأسئلة وقيم نفسك.", "راجع الكتاب المدرسي للتأكد."
    ]), accent=GREEN, fill="F8FFF9", numbered=True)

    heading(doc, "خريطة المحتوى")
    content_map = data.get("content_map", [])
    if isinstance(content_map, list):
        rows = []
        for item in content_map:
            if isinstance(item, dict):
                rows.append([item.get("title", ""), item.get("description", "")])
            else:
                rows.append([str(item), ""])
        simple_table(doc, ["المحور", "ماذا أراجع؟"], rows, header_color=BLUE)

    for idx, section in enumerate(data.get("sections", []), 1):
        heading(doc, f"{ar_num(idx)}- {section.get('title', 'قسم')}")
        if section.get("summary"):
            p(doc, section["summary"], bold=False, size=10.8, color=DARK_TEAL)
        bullet_box(doc, "أهم النقاط", section.get("key_points", []), accent=TEAL, fill="F4FDFF")
        bullet_box(doc, "التعريفات", [f"{d.get('term')}: {d.get('definition')}" if isinstance(d, dict) else str(d) for d in section.get("definitions", [])], accent=PURPLE, fill="FAF5FF")
        bullet_box(doc, "أمثلة", section.get("examples", []), accent=ORANGE, fill="FFF8E1")
        bullet_box(doc, "تذكّر", section.get("remember", []), accent=GREEN, fill="F8FFF9")
        bullet_box(doc, "انتبه", section.get("warnings", []), accent=RED, fill="FFF5F5")

    heading(doc, "أسئلة المراجعة")
    qrows = []
    for i, q in enumerate(data.get("review_questions", []), 1):
        if isinstance(q, dict):
            qrows.append([ar_num(i), q.get("question", ""), q.get("answer", "")])
        else:
            qrows.append([ar_num(i), str(q), ""])
    simple_table(doc, ["م", "السؤال", "الإجابة"], qrows, header_color=DARK_TEAL)

    heading(doc, "جدول المذاكرة")
    srows = []
    for item in data.get("study_plan", []):
        if isinstance(item, dict):
            srows.append([item.get("day", ""), item.get("topic", ""), item.get("task", ""), "☐"])
    if srows:
        simple_table(doc, ["اليوم", "الموضوع", "المطلوب", "تم"], srows, header_color=GREEN)

    p(doc, "أحسنت يا بطل! الآن أنت جاهز للمراجعة بثقة.", bold=True, size=14, color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, font=HEAD_FONT)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    return out_path
