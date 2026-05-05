"""
lc_generator.py
Generates a Leaving Certificate PDF matching the Pioneer Semi English Medium
School format — bordered header, red title banner, box-grid ID fields,
underline fields, three-signature footer, and legal notice strip.

Requires: reportlab  (pip install reportlab)
"""

import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.colors import HexColor, black, white, red
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus.flowables import Flowable

# ── Paths ─────────────────────────────────────────────────────────────────────
GENERATED_DIR = os.path.join(os.path.dirname(__file__), "generated")

# ── Colours ───────────────────────────────────────────────────────────────────
MAROON   = HexColor("#8B0000")
RED      = HexColor("#CC0000")
DARK     = HexColor("#1a1a1a")
MID      = HexColor("#444444")
LIGHT_BG = HexColor("#fdf6f0")

PAGE_W, PAGE_H = A4
LM = 1.4 * cm   # left margin
RM = 1.4 * cm   # right margin
TM = 1.2 * cm
BM = 1.2 * cm
CONTENT_W = PAGE_W - LM - RM


# =============================================================================
# Custom Flowables
# =============================================================================

class BoxRow(Flowable):
    """
    A labelled row of small square boxes (like the Student ID / PEN No fields).
    label  : text before the boxes
    n      : number of boxes
    box_sz : side length of each box in points
    """
    def __init__(self, label: str, n: int, box_sz: float = 14,
                 gap: float = 2, label_font="Helvetica",
                 label_size: float = 8.5):
        super().__init__()
        self.label      = label
        self.n          = n
        self.box_sz     = box_sz
        self.gap        = gap
        self.label_font = label_font
        self.label_size = label_size
        self.hAlign     = "LEFT"

    def wrap(self, aw, ah):
        self.width  = aw
        self.height = self.box_sz + 4
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFont(self.label_font, self.label_size)
        c.setFillColor(DARK)
        c.drawString(0, (self.box_sz - self.label_size) / 2 + 1, self.label)

        # measure label width
        lw = c.stringWidth(self.label, self.label_font, self.label_size) + 6
        x  = lw
        c.setStrokeColor(MAROON)
        c.setLineWidth(0.6)
        for _ in range(self.n):
            c.rect(x, 0, self.box_sz, self.box_sz, fill=0)
            x += self.box_sz + self.gap


class UnderlinedField(Flowable):
    """
    One or more label+underline pairs on a single line.
    items: list of (label_text, underline_fraction_of_remaining_width)
    """
    def __init__(self, items: list, font="Helvetica", size: float = 8.5,
                 line_y: float = -2, line_w: float = 0.5):
        super().__init__()
        self.items  = items   # [(label, fraction), ...]
        self.font   = font
        self.size   = size
        self.line_y = line_y
        self.line_w = line_w
        self.hAlign = "LEFT"

    def wrap(self, aw, ah):
        self.width  = aw
        self.height = self.size + 8
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFont(self.font, self.size)
        c.setFillColor(DARK)
        c.setStrokeColor(MAROON)
        c.setLineWidth(self.line_w)

        x        = 0
        # Strip any HTML-like tags for width measurement and drawing
        import re as _re
        def _strip(s):
            return _re.sub(r"<[^>]+>", "", s)

        total_lw = sum(
            c.stringWidth(_strip(lbl), self.font, self.size)
            for lbl, _ in self.items
        )
        remaining = self.width - total_lw
        fracs     = [f for _, f in self.items]
        frac_sum  = sum(fracs) or 1

        for label, frac in self.items:
            clean = _strip(label)
            lw = c.stringWidth(clean, self.font, self.size)
            # Use bold font for labels wrapped in <b>
            if "<b>" in label:
                c.setFont(self.font + "-Bold" if "Bold" not in self.font
                          else self.font, self.size)
            else:
                c.setFont(self.font, self.size)
            c.drawString(x, 2, clean)
            x += lw
            uw = remaining * (frac / frac_sum)
            if uw > 0:
                c.line(x, self.line_y, x + uw, self.line_y)
            x += uw


class NameSubLabels(Flowable):
    """Three centred sub-labels: (Name)  (Father Name)  (Surname)"""
    def __init__(self, font="Helvetica-Oblique", size: float = 7.5):
        super().__init__()
        self.font = font
        self.size = size

    def wrap(self, aw, ah):
        self.width  = aw
        self.height = self.size + 4
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFont(self.font, self.size)
        c.setFillColor(MID)
        labels = ["(Name)", "(Father Name)", "(Surname)"]
        third  = self.width / 3
        for i, lbl in enumerate(labels):
            lw = c.stringWidth(lbl, self.font, self.size)
            c.drawString(i * third + (third - lw) / 2, 0, lbl)


class HRule(Flowable):
    """Thin horizontal rule."""
    def __init__(self, color=MAROON, thickness: float = 0.5,
                 space_before: float = 2, space_after: float = 2):
        super().__init__()
        self.color        = color
        self.thickness    = thickness
        self.space_before = space_before
        self.space_after  = space_after

    def wrap(self, aw, ah):
        self.width  = aw
        self.height = self.space_before + self.thickness + self.space_after
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setStrokeColor(self.color)
        c.setLineWidth(self.thickness)
        c.line(0, self.space_after, self.width, self.space_after)


# =============================================================================
# Style registry
# =============================================================================

def _make_styles() -> dict:
    base = getSampleStyleSheet()

    def ps(name, **kw):
        return ParagraphStyle(name, parent=base["Normal"], **kw)

    return {
        "school":    ps("school",    fontName="Helvetica-Bold",   fontSize=15,
                        textColor=MAROON, alignment=TA_CENTER, spaceAfter=1),
        "address":   ps("address",   fontName="Helvetica-Bold",   fontSize=9,
                        textColor=DARK,   alignment=TA_CENTER, spaceAfter=2),
        "meta_l":    ps("meta_l",    fontName="Helvetica",        fontSize=8,
                        textColor=DARK,   alignment=TA_LEFT),
        "meta_r":    ps("meta_r",    fontName="Helvetica",        fontSize=8,
                        textColor=DARK,   alignment=TA_RIGHT),
        "lc_title":  ps("lc_title",  fontName="Helvetica-Bold",   fontSize=14,
                        textColor=MAROON, alignment=TA_CENTER),
        "field":     ps("field",     fontName="Helvetica",        fontSize=8.5,
                        textColor=DARK,   leading=13),
        "bold_field":ps("bold_field",fontName="Helvetica-Bold",   fontSize=8.5,
                        textColor=DARK),
        "sig_name":  ps("sig_name",  fontName="Helvetica-Bold",   fontSize=8.5,
                        textColor=DARK,   alignment=TA_CENTER),
        "notice":    ps("notice",    fontName="Helvetica-Oblique", fontSize=7,
                        textColor=DARK,   alignment=TA_CENTER, leading=10),
        "lc_no":     ps("lc_no",     fontName="Helvetica-Bold",   fontSize=11,
                        textColor=RED,    alignment=TA_RIGHT),
    }


# =============================================================================
# Section builders
# =============================================================================

def _school_header(data: dict, st: dict) -> list:
    """Top bordered block: school name, address, meta rows."""
    school = data.get("school_name", "School Name").strip() or "School Name"
    mob    = data.get("school_mob",   "")
    email  = data.get("school_email", "")
    rg     = data.get("school_rg",    "")
    medium = data.get("school_medium","")
    index  = data.get("school_index", "")
    udise  = data.get("school_udise", "")
    board  = data.get("school_board", "")
    addr   = data.get("school_addr",  "")

    story = []

    # Outer border drawn via a single-cell Table
    inner_rows = []

    # Row 0: org name (small, centred)
    org = data.get("school_org", "")
    if org:
        inner_rows.append([Paragraph(org, st["meta_l"])])

    # Row 1: school name
    inner_rows.append([Paragraph(school, st["school"])])

    # Row 2: address
    if addr:
        inner_rows.append([Paragraph(addr, st["address"])])

    # Row 3: mob / email
    if mob or email:
        mob_p   = Paragraph(f"Mob. No. {mob}", st["meta_l"])
        email_p = Paragraph(f"Email : {email}", st["meta_r"])
        inner_rows.append(
            [Table([[mob_p, email_p]],
                   colWidths=[CONTENT_W * 0.5, CONTENT_W * 0.5],
                   style=[("LEFTPADDING",  (0,0),(-1,-1), 0),
                          ("RIGHTPADDING", (0,0),(-1,-1), 0),
                          ("TOPPADDING",   (0,0),(-1,-1), 0),
                          ("BOTTOMPADDING",(0,0),(-1,-1), 0)])]
        )

    # Row 4: Rg / Medium
    if rg or medium:
        rg_p  = Paragraph(f"Rg. No.  {rg}", st["meta_l"])
        med_p = Paragraph(f"Medium : {medium}", st["meta_r"])
        inner_rows.append(
            [Table([[rg_p, med_p]],
                   colWidths=[CONTENT_W * 0.6, CONTENT_W * 0.4],
                   style=[("LEFTPADDING",  (0,0),(-1,-1), 0),
                          ("RIGHTPADDING", (0,0),(-1,-1), 0),
                          ("TOPPADDING",   (0,0),(-1,-1), 0),
                          ("BOTTOMPADDING",(0,0),(-1,-1), 0)])]
        )

    # Row 5: Index / UDISE / Board
    if index or udise or board:
        idx_p   = Paragraph(f"INDEX No. : {index}", st["meta_l"])
        udise_p = Paragraph(f"U-DISE CODE : {udise}", st["meta_l"])
        board_p = Paragraph(f"Board : {board}", st["meta_r"])
        inner_rows.append(
            [Table([[idx_p, udise_p, board_p]],
                   colWidths=[CONTENT_W*0.28, CONTENT_W*0.42, CONTENT_W*0.30],
                   style=[("LEFTPADDING",  (0,0),(-1,-1), 0),
                          ("RIGHTPADDING", (0,0),(-1,-1), 0),
                          ("TOPPADDING",   (0,0),(-1,-1), 0),
                          ("BOTTOMPADDING",(0,0),(-1,-1), 0)])]
        )

    # Wrap everything in a bordered table
    tbl = Table(
        inner_rows,
        colWidths=[CONTENT_W],
        style=[
            ("BOX",          (0,0),(-1,-1), 1.2, MAROON),
            ("TOPPADDING",   (0,0),(-1,-1), 3),
            ("BOTTOMPADDING",(0,0),(-1,-1), 3),
            ("LEFTPADDING",  (0,0),(-1,-1), 6),
            ("RIGHTPADDING", (0,0),(-1,-1), 6),
        ],
    )
    story.append(tbl)
    return story


def _lc_title_row(lc_number: str, st: dict) -> Table:
    """Red-bordered 'LEAVING CERTIFICATE' title with LC number on right."""
    title = Paragraph("LEAVING CERTIFICATE", st["lc_title"])
    no    = Paragraph(f"No. :  {lc_number}", st["lc_no"])
    tbl   = Table(
        [[title, no]],
        colWidths=[CONTENT_W * 0.72, CONTENT_W * 0.28],
        style=[
            ("BOX",          (0,0),(-1,-1), 1.5, MAROON),
            ("TOPPADDING",   (0,0),(-1,-1), 5),
            ("BOTTOMPADDING",(0,0),(-1,-1), 5),
            ("LEFTPADDING",  (0,0),(-1,-1), 8),
            ("RIGHTPADDING", (0,0),(-1,-1), 8),
            ("VALIGN",       (0,0),(-1,-1), "MIDDLE"),
        ],
    )
    return tbl


def _gen_reg_row(gen_reg: str, st: dict) -> Table:
    """General Reg.No. row."""
    left  = Paragraph("General Reg.No.", st["field"])
    right = Paragraph(f"No. :  {gen_reg}", st["lc_no"])
    tbl   = Table(
        [[left, right]],
        colWidths=[CONTENT_W * 0.6, CONTENT_W * 0.4],
        style=[
            ("TOPPADDING",   (0,0),(-1,-1), 4),
            ("BOTTOMPADDING",(0,0),(-1,-1), 2),
            ("LEFTPADDING",  (0,0),(-1,-1), 0),
            ("RIGHTPADDING", (0,0),(-1,-1), 0),
            ("VALIGN",       (0,0),(-1,-1), "MIDDLE"),
        ],
    )
    return tbl


def _signature_row(st: dict) -> Table:
    """Three signature blocks: Class Teacher | Clerk | HM/Principal."""
    def sig(role):
        return [
            Paragraph("_" * 22, st["sig_name"]),
            Paragraph(role, st["sig_name"]),
        ]

    tbl = Table(
        [[ sig("Class Teacher"), sig("Clerk"), sig("HM / Principal") ]],
        colWidths=[CONTENT_W / 3] * 3,
        style=[
            ("ALIGN",        (0,0),(-1,-1), "CENTER"),
            ("VALIGN",       (0,0),(-1,-1), "BOTTOM"),
            ("TOPPADDING",   (0,0),(-1,-1), 10),
            ("BOTTOMPADDING",(0,0),(-1,-1), 4),
            ("LINEABOVE",    (0,0),(-1,0),  0.5, MAROON),
        ],
    )
    return tbl


def _notice_box(st: dict) -> Table:
    """Bottom legal notice strip."""
    text = (
        "No Change in any entry in this certificate shall be made except by "
        "the authority issuing it and any infringement of this requirement is "
        "liable to involve the imposition of penalty such as that of rustication."
    )
    tbl = Table(
        [[Paragraph(text, st["notice"])]],
        colWidths=[CONTENT_W],
        style=[
            ("BOX",          (0,0),(-1,-1), 0.8, MAROON),
            ("TOPPADDING",   (0,0),(-1,-1), 4),
            ("BOTTOMPADDING",(0,0),(-1,-1), 4),
            ("LEFTPADDING",  (0,0),(-1,-1), 6),
            ("RIGHTPADDING", (0,0),(-1,-1), 6),
            ("BACKGROUND",   (0,0),(-1,-1), LIGHT_BG),
        ],
    )
    return tbl


# =============================================================================
# Main generator
# =============================================================================

def generate_lc(data: dict) -> str:
    """
    Generate a PDF Leaving Certificate matching the Pioneer School format.

    Expected keys (all strings, all optional except lc_number / full_name):
        lc_number, full_name, father_name, mother_name,
        dob, dob_words, nationality, religion, caste, sub_caste,
        place_of_birth, admission_date, leaving_date, last_class,
        reason_leaving, remarks,
        school_name, school_org, school_addr, school_mob, school_email,
        school_rg, school_medium, school_index, school_udise, school_board,
        gen_reg, pen_no, student_id_no, uid_no,
        mother_tongue, taluka, district, state,
        progress, gender, class_since, date_day, date_month, date_year

    Returns the absolute path to the saved PDF.
    """
    os.makedirs(GENERATED_DIR, exist_ok=True)

    lc_num   = data.get("lc_number", "").strip() or "N/A"
    safe_id  = "".join(c for c in lc_num if c.isalnum() or c in "-_")
    filename = f"LC_{safe_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(GENERATED_DIR, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        leftMargin=LM, rightMargin=RM,
        topMargin=TM,  bottomMargin=BM,
        title="Leaving Certificate",
        author="LCMS",
    )

    st    = _make_styles()
    story = []

    # ── 1. School header ──────────────────────────────────────────────────────
    story.extend(_school_header(data, st))
    story.append(Spacer(1, 3 * mm))

    # ── 2. "LEAVING CERTIFICATE" title ───────────────────────────────────────
    story.append(_lc_title_row(lc_num, st))
    story.append(Spacer(1, 2 * mm))

    # ── 3. General Reg No ─────────────────────────────────────────────────────
    story.append(_gen_reg_row(data.get("gen_reg", ""), st))
    story.append(HRule())

    # ── 4. Student ID boxes ───────────────────────────────────────────────────
    story.append(BoxRow("Student ID :  ", n=20, box_sz=13))
    story.append(Spacer(1, 1 * mm))
    story.append(BoxRow("PEN No.      ", n=15, box_sz=13))
    story.append(Spacer(1, 1 * mm))
    story.append(BoxRow("U.I.D.No. (Aadhar Card)  ", n=14, box_sz=13))
    story.append(HRule(space_before=4))

    # ── 5. Student full name ──────────────────────────────────────────────────
    story.append(UnderlinedField(
        [("Students Full Name :  ", 1.0)], size=8.5))
    story.append(NameSubLabels())
    story.append(Spacer(1, 1 * mm))

    # ── 6. Mother / Nationality / Mother tongue ───────────────────────────────
    nat = data.get("nationality", "INDIAN") or "INDIAN"
    story.append(UnderlinedField([
        ("Mother's Name :  ",              0.30),
        ("  Nationality : " + nat + "   Mother tongue :  ", 0.30),
    ], size=8.5))

    # ── 7. Religion / Caste / Sub-Caste ──────────────────────────────────────
    story.append(UnderlinedField([
        ("Religion :  ",   0.25),
        ("  Caste :  ",    0.30),
        ("  Sub Caste :  ", 0.35),
    ], size=8.5))

    # ── 8. Place of birth ─────────────────────────────────────────────────────
    story.append(UnderlinedField([
        ("Place of Birth (Village / City) :  ", 0.45),
        ("  Tq.  ",                             0.45),
    ], size=8.5))
    story.append(UnderlinedField([
        ("Dist.  ",     0.38),
        ("  State :  ", 0.38),
        ("  Country : INDIA", 0.0),
    ], size=8.5))

    # ── 9. Date of birth ──────────────────────────────────────────────────────
    story.append(UnderlinedField([
        ("Date of Birth in Words & in Figures :  ", 1.0),
    ], size=8.5))
    story.append(UnderlinedField([
        ("     In word :  ", 1.0),
    ], size=8.5))

    # ── 10. Last school ───────────────────────────────────────────────────────
    story.append(UnderlinedField([
        ("Last School Attended & Class :  ", 1.0),
    ], size=8.5))
    story.append(HRule(space_before=4))

    # ── 11. Admission / Class ─────────────────────────────────────────────────
    story.append(UnderlinedField([
        ("Admission Date :  ", 0.50),
        ("  Class :  ",        0.40),
    ], size=8.5))

    # ── 12. Progress / Gender ─────────────────────────────────────────────────
    story.append(UnderlinedField([
        ("Progress :  ", 0.50),
        ("  Gender :  ", 0.40),
    ], size=8.5))

    # ── 13. Class since ───────────────────────────────────────────────────────
    story.append(UnderlinedField([
        ("Class in Which studying and since when (Words & Figures)  ", 1.0),
    ], size=8.5))
    story.append(UnderlinedField([("  ", 1.0)], size=8.5))   # blank continuation line

    # ── 14. Reason / Remarks ──────────────────────────────────────────────────
    story.append(UnderlinedField([
        ("Reason for Leaving :  ", 1.0),
    ], size=8.5))
    story.append(UnderlinedField([
        ("Remarks :  ", 1.0),
    ], size=8.5))

    # ── 15. Certification line ────────────────────────────────────────────────
    story.append(Spacer(1, 1 * mm))
    story.append(Paragraph(
        "Certified that the above information is in accordance with the "
        "school records (General Reg.....)",
        st["field"],
    ))

    # ── 16. Date row ──────────────────────────────────────────────────────────
    story.append(Spacer(1, 1 * mm))
    story.append(UnderlinedField([
        ("Date :  ",  0.28),
        ("  Month :  ", 0.30),
        ("  Year :  ",  0.32),
    ], size=8.5))
    story.append(Spacer(1, 3 * mm))

    # ── 17. Signatures ────────────────────────────────────────────────────────
    story.append(_signature_row(st))
    story.append(Spacer(1, 3 * mm))

    # ── 18. Legal notice ──────────────────────────────────────────────────────
    story.append(_notice_box(st))

    doc.build(story)
    return filepath
