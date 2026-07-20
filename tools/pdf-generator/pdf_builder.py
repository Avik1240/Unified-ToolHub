"""
pdf_builder.py — Professional PDF builder using ReportLab Platypus
Handles: cover page, TOC, chapters, tables, callout boxes, MCQ blocks,
         headers/footers, page numbers, color coding.
"""

from io import BytesIO
from typing import Optional, List, Tuple

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, NextPageTemplate,
    Paragraph, Spacer, Table, TableStyle, PageBreak,
    KeepTogether, HRFlowable
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.colors import Color, HexColor


# ─────────────────────────────────────────────────────────────────────────────
#  Colour palette
# ─────────────────────────────────────────────────────────────────────────────
C_WHITE   = colors.white
C_BLACK   = colors.black
C_LGREY   = HexColor("#F2F4F8")
C_MGREY   = HexColor("#C8CDD6")
C_DGREY   = HexColor("#4A4F5A")
C_YELLOW  = HexColor("#FFF3CD")
C_YLINE   = HexColor("#E6A817")
C_GREEN   = HexColor("#D4EDDA")
C_GLINE   = HexColor("#28A745")
C_RED     = HexColor("#F8D7DA")
C_RLINE   = HexColor("#DC3545")
C_BLUE    = HexColor("#D0E8FF")
C_BLINE   = HexColor("#0070C0")

PAGE_W, PAGE_H = A4


def _vol_color(rgb_tuple: tuple) -> Color:
    """Convert (r, g, b) 0-1 tuple to ReportLab Color."""
    return Color(*rgb_tuple)


# ─────────────────────────────────────────────────────────────────────────────
#  Style registry
# ─────────────────────────────────────────────────────────────────────────────

def build_styles(accent: Color) -> dict:
    base = getSampleStyleSheet()
    s = {}

    def ps(name, parent="Normal", **kw) -> ParagraphStyle:
        # Look up parent in our custom dict first, then fall back to ReportLab built-ins
        parent_style = s.get(parent) or base[parent]
        return ParagraphStyle(name, parent=parent_style, **kw)

    # Body
    s["body"] = ps("body", fontSize=10, leading=15, spaceAfter=6,
                   textColor=C_BLACK, alignment=TA_JUSTIFY)
    s["body_small"] = ps("body_small", "body", fontSize=8.5, leading=12)

    # Headings
    s["h1"] = ps("h1", "Heading1", fontSize=20, leading=26, spaceBefore=18,
                 spaceAfter=10, textColor=accent, fontName="Helvetica-Bold",
                 borderPad=4)
    s["h2"] = ps("h2", "Heading2", fontSize=15, leading=20, spaceBefore=14,
                 spaceAfter=8, textColor=accent, fontName="Helvetica-Bold")
    s["h3"] = ps("h3", "Heading3", fontSize=12, leading=16, spaceBefore=10,
                 spaceAfter=6, textColor=C_DGREY, fontName="Helvetica-Bold")
    s["h4"] = ps("h4", "Heading4", fontSize=10.5, leading=14, spaceBefore=8,
                 spaceAfter=4, textColor=C_DGREY, fontName="Helvetica-BoldOblique")

    # Special
    s["bullet"] = ps("bullet", "body", leftIndent=14, firstLineIndent=-10,
                     spaceAfter=3, bulletFontName="Symbol", bulletFontSize=8)
    s["numbered"] = ps("numbered", "body", leftIndent=20, firstLineIndent=-16,
                       spaceAfter=3)
    s["note"]  = ps("note", "body_small", backColor=C_YELLOW,
                    borderColor=C_YLINE, borderWidth=1, borderPad=6,
                    leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=6)
    s["tip"]   = ps("tip",  "body_small", backColor=C_GREEN,
                    borderColor=C_GLINE, borderWidth=1, borderPad=6,
                    leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=6)
    s["warn"]  = ps("warn", "body_small", backColor=C_RED,
                    borderColor=C_RLINE, borderWidth=1, borderPad=6,
                    leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=6)
    s["data_box"] = ps("data_box", "body", backColor=C_BLUE,
                       borderColor=C_BLINE, borderWidth=1, borderPad=6,
                       leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=6,
                       fontName="Helvetica-Bold")
    s["question"]  = ps("question", "body", fontName="Helvetica-Bold",
                        textColor=accent, spaceBefore=8, spaceAfter=2)
    s["answer"]    = ps("answer", "body", leftIndent=12, spaceAfter=4)
    s["toc_h1"]    = ps("toc_h1", "body", fontName="Helvetica-Bold",
                        fontSize=11, leftIndent=0)
    s["toc_h2"]    = ps("toc_h2", "body", fontSize=10, leftIndent=14)
    s["toc_h3"]    = ps("toc_h3", "body", fontSize=9, leftIndent=26,
                        textColor=C_DGREY)
    s["cover_title"]  = ps("cover_title", fontSize=30, leading=36,
                            fontName="Helvetica-Bold", textColor=C_WHITE,
                            alignment=TA_CENTER)
    s["cover_sub"]    = ps("cover_sub", fontSize=14, leading=20,
                            fontName="Helvetica", textColor=C_WHITE,
                            alignment=TA_CENTER)
    s["cover_vol"]    = ps("cover_vol", fontSize=18, leading=24,
                            fontName="Helvetica-Bold", textColor=C_WHITE,
                            alignment=TA_CENTER)
    s["footer_text"]  = ps("footer_text", fontSize=8, textColor=C_DGREY,
                            alignment=TA_CENTER)
    s["mcq_q"]    = ps("mcq_q", "body", fontName="Helvetica-Bold",
                        spaceBefore=8, spaceAfter=2)
    s["mcq_opt"]  = ps("mcq_opt", "body_small", leftIndent=16, spaceAfter=2)
    s["mcq_ans"]  = ps("mcq_ans", "body_small", backColor=C_GREEN,
                       borderColor=C_GLINE, borderWidth=1, borderPad=4,
                       leftIndent=16, spaceAfter=4)

    return s


# ─────────────────────────────────────────────────────────────────────────────
#  Table helpers
# ─────────────────────────────────────────────────────────────────────────────

def make_data_table(headers: List[str], rows: List[List[str]],
                    accent: Color,
                    col_widths: Optional[List[float]] = None) -> Table:
    """Build a styled data table."""
    data = [headers] + rows
    t = Table(data, colWidths=col_widths, repeatRows=1)
    n = len(rows)

    style_cmds = [
        # Header row
        ("BACKGROUND",   (0, 0), (-1, 0), accent),
        ("TEXTCOLOR",    (0, 0), (-1, 0), C_WHITE),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, 0), 9),
        ("ALIGN",        (0, 0), (-1, 0), "CENTER"),
        ("BOTTOMPADDING",(0, 0), (-1, 0), 6),
        ("TOPPADDING",   (0, 0), (-1, 0), 6),
        # Body rows
        ("FONTNAME",     (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",     (0, 1), (-1, -1), 8.5),
        ("ALIGN",        (0, 1), (-1, -1), "LEFT"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",   (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 1), (-1, -1), 4),
        ("GRID",         (0, 0), (-1, -1), 0.4, C_MGREY),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [C_WHITE, C_LGREY]),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


def make_kv_table(pairs: List[Tuple[str, str]], accent: Color,
                  label_width: float = 5 * cm) -> Table:
    """Two-column key→value table (no header row)."""
    data = [[k, v] for k, v in pairs]
    avail = PAGE_W - 120        # approx usable width
    t = Table(data, colWidths=[label_width, avail - label_width])
    t.setStyle(TableStyle([
        ("FONTNAME",      (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",      (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("BACKGROUND",    (0, 0), (0, -1), C_LGREY),
        ("TEXTCOLOR",     (0, 0), (0, -1), accent),
        ("GRID",          (0, 0), (-1, -1), 0.3, C_MGREY),
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [C_WHITE, C_LGREY]),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    return t


# ─────────────────────────────────────────────────────────────────────────────
#  Page templates
# ─────────────────────────────────────────────────────────────────────────────

class HandbookDoc(BaseDocTemplate):
    """
    Custom BaseDocTemplate with:
      - Cover page (no header/footer)
      - TOC page
      - Body pages (header + footer with page numbers)
    """

    def __init__(self, filepath: str, vol_info: dict, styles: dict):
        self.vol_info = vol_info
        self.styles   = styles
        self.accent   = _vol_color(vol_info["color"])
        self._current_chapter = ""

        super().__init__(
            filepath,
            pagesize=A4,
            leftMargin=60, rightMargin=60,
            topMargin=72,  bottomMargin=72,
            title=vol_info["title"],
            author="RBI Grade B 2026 Prep",
        )
        self._build_templates()

    def _build_templates(self):
        W, H = PAGE_W, PAGE_H
        lm, rm, tm, bm = 60, 60, 72, 72

        # Cover — full bleed, no margins
        cover_frame = Frame(0, 0, W, H, leftPadding=0, rightPadding=0,
                            topPadding=0, bottomPadding=0, id="cover")
        cover_tpl = PageTemplate(id="Cover", frames=[cover_frame],
                                 onPage=self._draw_cover)

        # TOC + body
        body_frame = Frame(lm, bm, W - lm - rm, H - tm - bm,
                           id="body", showBoundary=0)
        body_tpl = PageTemplate(id="Body", frames=[body_frame],
                                onPage=self._draw_body_page)

        self.addPageTemplates([cover_tpl, body_tpl])

    def _draw_cover(self, canvas, doc):
        W, H = PAGE_W, PAGE_H
        accent = self.accent

        # Background gradient (solid color)
        canvas.setFillColor(accent)
        canvas.rect(0, 0, W, H, fill=1, stroke=0)

        # Decorative bar at bottom
        canvas.setFillColor(colors.Color(0, 0, 0, alpha=0.25))
        canvas.rect(0, 0, W, H * 0.28, fill=1, stroke=0)

        # Volume badge
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 13)
        vol_num = self.vol_info.get("vol_num", "")
        canvas.drawCentredString(W / 2, H * 0.82,
                                 f"VOLUME {vol_num}")

        # Title
        canvas.setFont("Helvetica-Bold", 28)
        title = self.vol_info["title"]
        # Wrap long titles
        words = title.split()
        lines, line = [], []
        for w in words:
            line.append(w)
            if len(" ".join(line)) > 30:
                lines.append(" ".join(line[:-1]))
                line = [w]
        lines.append(" ".join(line))
        y = H * 0.70
        for l in lines:
            canvas.drawCentredString(W / 2, y, l)
            y -= 34

        # Subtitle
        canvas.setFont("Helvetica", 12)
        canvas.drawCentredString(W / 2, H * 0.52, self.vol_info["subtitle"])

        # Bottom info
        canvas.setFont("Helvetica", 10)
        canvas.setFillColor(colors.Color(1, 1, 1, alpha=0.8))
        canvas.drawCentredString(W / 2, 80,
            "RBI Grade B 2026  |  Phase 1 + Phase 2 + Interview")
        canvas.drawCentredString(W / 2, 62,
            "Based on: Economic Survey 2025-26 · Budget 2026-27 · RBI Publications")

    def _draw_body_page(self, canvas, doc):
        W, H = PAGE_W, PAGE_H
        accent = self.accent
        pg = doc.page

        # Top rule
        canvas.setStrokeColor(accent)
        canvas.setLineWidth(2)
        canvas.line(60, H - 52, W - 60, H - 52)

        # Header text
        canvas.setFillColor(accent)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawString(60, H - 46, self.vol_info["title"])
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(C_DGREY)
        canvas.drawRightString(W - 60, H - 46, self._current_chapter)

        # Bottom rule
        canvas.setStrokeColor(C_MGREY)
        canvas.setLineWidth(0.5)
        canvas.line(60, 52, W - 60, 52)

        # Page number
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(C_DGREY)
        canvas.drawCentredString(W / 2, 38, f"— {pg} —")

        # Footer branding
        canvas.setFont("Helvetica", 7)
        canvas.drawString(60, 38, "RBI Grade B 2026")
        canvas.drawRightString(W - 60, 38, "Confidential — For Exam Preparation Only")

    def afterFlowable(self, flowable):
        """Track current chapter for header."""
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            if style in ("h1", "h2"):
                self._current_chapter = flowable.getPlainText()[:60]


# ─────────────────────────────────────────────────────────────────────────────
#  High-level content builders
# ─────────────────────────────────────────────────────────────────────────────

class HandbookBuilder:
    """
    Thin wrapper around HandbookDoc.
    Usage:
        hb = HandbookBuilder(vol_info, filepath)
        hb.cover()
        hb.chapter("1. Economic Overview", content_paragraphs)
        hb.build()
    """

    def __init__(self, vol_info: dict, filepath: str):
        self.vol_info = vol_info
        self.accent   = _vol_color(vol_info["color"])
        self.styles   = build_styles(self.accent)
        self.doc      = HandbookDoc(filepath, vol_info, self.styles)
        self.story: List = []

    # ── Cover + TOC setup ─────────────────────────────────────────────────────

    def cover(self):
        """Add cover page."""
        self.story.append(NextPageTemplate("Body"))
        self.story.append(PageBreak())

    # ── Structural elements ────────────────────────────────────────────────────

    def h1(self, text: str):
        self.story.append(Paragraph(text, self.styles["h1"]))

    def h2(self, text: str):
        self.story.append(Paragraph(text, self.styles["h2"]))

    def h3(self, text: str):
        self.story.append(Paragraph(text, self.styles["h3"]))

    def h4(self, text: str):
        self.story.append(Paragraph(text, self.styles["h4"]))

    def p(self, text: str):
        """Add a body paragraph. Handles None gracefully."""
        if text:
            self.story.append(Paragraph(text, self.styles["body"]))

    def bullets(self, items: List[str]):
        for item in items:
            self.story.append(
                Paragraph(f"• {item}", self.styles["bullet"])
            )

    def numbered_list(self, items: List[str]):
        for i, item in enumerate(items, 1):
            self.story.append(
                Paragraph(f"{i}. {item}", self.styles["numbered"])
            )

    def spacer(self, h: float = 0.3):
        self.story.append(Spacer(1, h * cm))

    def rule(self):
        self.story.append(
            HRFlowable(width="100%", thickness=0.5,
                       color=C_MGREY, spaceAfter=6, spaceBefore=6)
        )

    def page_break(self):
        self.story.append(PageBreak())

    # ── Callout boxes ──────────────────────────────────────────────────────────

    def note(self, text: str):
        self.story.append(
            Paragraph(f"📝 <b>NOTE:</b> {text}", self.styles["note"])
        )

    def tip(self, text: str):
        self.story.append(
            Paragraph(f"✅ <b>EXAM TIP:</b> {text}", self.styles["tip"])
        )

    def warn(self, text: str):
        self.story.append(
            Paragraph(f"⚠️ <b>CAUTION:</b> {text}", self.styles["warn"])
        )

    def data_box(self, text: str):
        self.story.append(
            Paragraph(f"📊 <b>KEY DATA:</b> {text}", self.styles["data_box"])
        )

    # ── Tables ─────────────────────────────────────────────────────────────────

    def table(self, headers: List[str], rows: List[List[str]],
              col_widths: Optional[List[float]] = None):
        self.story.append(Spacer(1, 4))
        self.story.append(
            make_data_table(headers, rows, self.accent, col_widths)
        )
        self.story.append(Spacer(1, 6))

    def kv_table(self, pairs: List[Tuple[str, str]], label_width: float = 5*cm):
        self.story.append(Spacer(1, 4))
        self.story.append(make_kv_table(pairs, self.accent, label_width))
        self.story.append(Spacer(1, 6))

    # ── MCQ block ─────────────────────────────────────────────────────────────

    def mcq(self, qnum: int, question: str,
            options: List[str], answer: str, explanation: str):
        block = [
            Paragraph(f"Q{qnum}. {question}", self.styles["mcq_q"]),
        ]
        labels = ["(a)", "(b)", "(c)", "(d)"]
        for lbl, opt in zip(labels, options):
            block.append(Paragraph(f"{lbl} {opt}", self.styles["mcq_opt"]))
        block.append(
            Paragraph(f"✔ Answer: {answer} — {explanation}",
                      self.styles["mcq_ans"])
        )
        self.story.append(KeepTogether(block))
        self.story.append(Spacer(1, 2))

    # ── Descriptive question ──────────────────────────────────────────────────

    def descriptive_q(self, qnum: int, marks: int, question: str, answer: str):
        self.story.append(
            Paragraph(f"Q{qnum}. [{marks} Marks]  {question}",
                      self.styles["question"])
        )
        self.story.append(
            Paragraph(answer, self.styles["answer"])
        )
        self.rule()

    # ── Chapter wrapper ───────────────────────────────────────────────────────

    def chapter(self, title: str, content_fn):
        """
        content_fn: callable(builder) → None
        Add a chapter: page break, H1, then call content_fn(self).
        """
        self.page_break()
        self.h1(title)
        self.rule()
        self.spacer(0.2)
        content_fn(self)

    # ── Build final PDF ───────────────────────────────────────────────────────

    def build(self):
        self.doc.multiBuild(self.story)
