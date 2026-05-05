# -*- coding: utf-8 -*-
"""
pdf_generator.py
Generates a School Leaving Certificate PDF.

Primary engine : weasyprint  (pip install weasyprint)
Fallback engine: reportlab   (pip install reportlab)
"""

import os
import re
from datetime import datetime

_BASE_DIR     = os.path.abspath(os.path.dirname(__file__))
TEMPLATE_PATH = os.path.join(_BASE_DIR, "templates", "lc_template.html")
GENERATED_DIR = os.path.join(_BASE_DIR, "generated")


# =============================================================================
# Public API
# =============================================================================

def generate_pdf(data: dict) -> str:
    os.makedirs(GENERATED_DIR, exist_ok=True)
    data = dict(data)
    data.setdefault("generated_on",
                    datetime.now().strftime("%d %B %Y, %I:%M %p"))
    data.setdefault("school_name", "School Name")
    data.setdefault("school_addr", "")

    lc_num    = data.get("lc_number", "LC")
    safe_name = re.sub(r"[^\w\-]", "_", str(lc_num))
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path  = os.path.join(GENERATED_DIR, f"LC_{safe_name}_{timestamp}.pdf")

    try:
        if not os.path.exists(TEMPLATE_PATH):
            raise FileNotFoundError("template missing")
        with open(TEMPLATE_PATH, "r", encoding="utf-8") as fh:
            html = fh.read()
        for key in re.findall(r"\{\{(\w+)\}\}", html):
            html = html.replace("{{" + key + "}}",
                                str(data.get(key, "")).strip())
        _write_with_weasyprint(html, pdf_path)
    except Exception:
        try:
            _write_with_reportlab(data, pdf_path)
        except ImportError:
            raise RuntimeError(
                "No PDF library found.\n\n"
                "Install one of:\n"
                "  pip install weasyprint\n"
                "  pip install reportlab"
            )
    return pdf_path


# =============================================================================
# Engine: weasyprint
# =============================================================================

def _write_with_weasyprint(html: str, pdf_path: str) -> None:
    from weasyprint import HTML
    HTML(string=html, base_url=_BASE_DIR).write_pdf(pdf_path)


# =============================================================================
# Engine: reportlab -- Pioneer School official LC format
# Coordinate system (points, origin = bottom-left of page):
#
#   X constants
#   -----------
#   X_LEFT        = 50   left edge of all content
#   X_LABEL       = 55   where every label starts
#   X_LINE_START  = 150  where every underline / value starts
#   X_LINE_END    = 550  where every underline ends (right edge)
#   X_RIGHT       = 555  right edge of content
#   X_MID         = 302  horizontal centre
#
#   Y constants
#   -----------
#   LINE_GAP = 25        vertical distance between consecutive rows
#   y        decreases by LINE_GAP for every new row
#   label text drawn at  y + 3   (sits just above the line)
#   underline drawn at   y       (the baseline)
#   value text drawn at  y + 2   (sits on the line)
# =============================================================================

def _write_with_reportlab(data: dict, pdf_path: str) -> None:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor
    from reportlab.lib import colors

    MAROON = HexColor("#800000")
    RED    = HexColor("#CC0000")
    BLACK  = colors.black

    PW, PH = A4

    XL  = 22.0
    XR  = PW - 22.0
    XM  = (XL + XR) / 2
    XI  = XL + 6
    LG  = 22.0
    RH  = 18.0
    IDH = 20.0

    def _y(t): return PH - t

    c = canvas.Canvas(pdf_path, pagesize=A4)

    def hline(y, x0=XL, x1=XR, lw=0.6):
        c.setStrokeColor(MAROON); c.setLineWidth(lw)
        c.line(x0, _y(y), x1, _y(y))

    def txt(s, x, y, font="Helvetica", size=8.5, color=BLACK, align="left"):
        if not s: return
        c.setFont(font, size); c.setFillColor(color)
        ry = _y(y) + 2
        if   align == "center": c.drawCentredString(x, ry, str(s))
        elif align == "right":  c.drawRightString(x, ry, str(s))
        else:                   c.drawString(x, ry, str(s))

    def sw(s, font="Helvetica", size=8.5):
        return c.stringWidth(str(s), font, size)

    def frect(y, h, lw=0.7):
        c.setStrokeColor(MAROON); c.setLineWidth(lw)
        c.rect(XL, _y(y + h), XR - XL, h, stroke=1, fill=0)

    def field(lbl, val, y, x0=None, x1=None):
        if x0 is None: x0 = XI
        if x1 is None: x1 = XR - 4
        c.setFont("Helvetica", 8.5); c.setFillColor(BLACK)
        c.drawString(x0, _y(y) + 2, str(lbl))
        ux = x0 + sw(lbl) + 3
        c.setStrokeColor(MAROON); c.setLineWidth(0.5)
        c.line(ux, _y(y), x1, _y(y))
        if val:
            c.setFont("Helvetica", 8.5); c.setFillColor(BLACK)
            c.drawString(ux + 2, _y(y) + 2, str(val))

    def id_row(y, lbl, val, n):
        frect(y, IDH)
        cy = y + IDH / 2
        txt(lbl, XI, cy)
        lw = sw(lbl) + XI + 4
        BOX = 11; GAP = 2
        n = min(n, int((XR - 8 - lw + GAP) / (BOX + GAP)))
        chars = list(str(val or ""))
        bb = _y(y + IDH) + (IDH - BOX) / 2
        c.setStrokeColor(MAROON); c.setLineWidth(0.5)
        for i in range(n):
            bx = lw + i * (BOX + GAP)
            c.rect(bx, bb, BOX, BOX, stroke=1, fill=0)
            if i < len(chars):
                c.setFont("Helvetica", 7); c.setFillColor(BLACK)
                c.drawCentredString(bx + BOX/2, bb + (BOX-7)/2, chars[i])

    def v(key, default=""):
        return str(data.get(key, default) or default).strip()

    lc_number    = v("lc_number")
    student_id   = v("student_id_no")
    pen_no       = v("pen_no")
    uid_no       = v("uid_no")
    full_name    = v("full_name")
    mother_name  = v("mother_name")
    nationality  = v("nationality", "INDIAN")
    mother_tongue= v("mother_tongue")
    religion     = v("religion")
    caste        = v("caste")
    sub_caste    = v("sub_caste")
    place_birth  = v("place_of_birth")
    taluka       = v("taluka")
    district     = v("district")
    state        = v("state")
    dob          = v("dob")
    dob_words    = v("dob_words")
    last_school  = v("last_school")
    adm_date     = v("admission_date")
    last_class   = v("last_class")
    progress     = v("progress")
    gender       = v("gender")
    class_since  = v("class_since")
    reason       = v("reason_leaving")
    remarks      = v("remarks")
    dob_display  = f"{dob}  ({dob_words})" if dob_words else dob

    y = 15.0

    # Outer double border
    c.setStrokeColor(MAROON); c.setLineWidth(1.8)
    c.rect(XL, _y(PH - 15), XR - XL, PH - 30, stroke=1, fill=0)
    c.setStrokeColor(MAROON); c.setLineWidth(0.4)
    c.rect(XL+2, _y(PH - 17), XR - XL - 4, PH - 34, stroke=1, fill=0)

    # Blank letterhead space
    y = 15 + 130

    # LEAVING CERTIFICATE title
    TW = 255; TH = 21; TR = 3; TS = 14
    c.setStrokeColor(MAROON); c.setLineWidth(1.5)
    c.roundRect(XM - TW/2, _y(y + TH), TW, TH, TR, stroke=1, fill=0)
    c.setFont("Helvetica-Bold", TS); c.setFillColor(MAROON)
    c.drawCentredString(XM, _y(y + TH) + (TH - TS)/2, "LEAVING CERTIFICATE")
    y += TH + 3

    # General Reg.No.
    frect(y, RH)
    cy = y + RH/2
    txt("General Reg.No.", XI, cy)
    lc_lbl = "No. :  "
    lc_lw  = sw(lc_lbl)
    lc_vw  = sw(lc_number, "Helvetica-Bold", 10)
    lc_x   = XR - 5 - lc_vw - lc_lw
    c.setFont("Helvetica", 8.5); c.setFillColor(BLACK)
    c.drawString(lc_x, _y(cy) + 2, lc_lbl)
    c.setFont("Helvetica-Bold", 10); c.setFillColor(RED)
    c.drawString(lc_x + lc_lw, _y(cy) + 2, lc_number)
    y += RH

    # ID box rows
    id_row(y, "Student ID :",              student_id, 20); y += IDH
    id_row(y, "PEN No.",                   pen_no,     15); y += IDH
    id_row(y, "U.I.D.No. (Aadhar Card) :", uid_no,     14); y += IDH

    # Gap before Students Full Name
    y += 22

    # Students Full Name — NO box, just the underline after the label
    # (The gap above already provides visual separation from the ID section)
    fn_lbl = "Students Full Name :"
    c.setFont("Helvetica", 8.5)
    fn_lw  = sw(fn_lbl)
    fn_x0  = XI + fn_lw + 3
    fn_x1  = XR - 4
    cy     = y + RH/2
    c.setFillColor(BLACK)
    c.drawString(XI, _y(cy) + 2, fn_lbl)
    c.setStrokeColor(MAROON); c.setLineWidth(0.5)
    c.line(fn_x0, _y(cy), fn_x1, _y(cy))
    if full_name:
        c.setFont("Helvetica", 8.5); c.setFillColor(BLACK)
        c.drawString(fn_x0 + 2, _y(cy) + 2, full_name)
    y += RH

    # (Name)  (Father Name)  (Surname) sub-labels
    # Plain italic text ONLY — no underlines — centred in thirds of the underline span
    # SUB_H must be large enough to keep clear separation from Mother's Name below
    SUB_H = 20
    seg   = (fn_x1 - fn_x0) / 3
    c.setFont("Helvetica-Oblique", 7.5); c.setFillColor(BLACK)
    for i, sub in enumerate(["(Name)", "(Father Name)", "(Surname)"]):
        sx0 = fn_x0 + seg * i
        sx1 = fn_x0 + seg * (i + 1) - 2
        cx  = sx0 + (sx1 - sx0) / 2
        # Draw label at top of row (y+3), no underline
        c.drawCentredString(cx, _y(y + 3) + 2, sub)
    y += SUB_H

    # Mother's Name | Nationality | Mother tongue
    field("Mother's Name :", mother_name, y, x1=280)
    txt("Nationality :", 285, y)
    nat_x = 285 + sw("Nationality :") + 3
    txt(nationality.upper(), nat_x, y, "Helvetica-Bold", 8.5)
    field("Mother tounge :", mother_tongue, y, x0=390, x1=XR-4)
    y += LG

    # Religion | Caste | Sub Caste
    field("Religion :",  religion,  y, x1=220)
    field("Caste :",     caste,     y, x0=225, x1=370)
    field("Sub Caste :", sub_caste, y, x0=375, x1=XR-4)
    y += LG

    # Place of Birth | Tq.
    field("Place of Birth (Village / City) :", place_birth, y, x1=360)
    field("Tq.", taluka, y, x0=365, x1=XR-4)
    y += LG

    # Dist. | State | Country : INDIA
    field("Dist.", district, y, x1=230)
    field("State :", state, y, x0=235, x1=390)
    txt("Country :", 395, y)
    cx2 = 395 + sw("Country :") + 3
    txt("INDIA", cx2, y, "Helvetica-Bold", 8.5)
    y += LG

    # Date of Birth in Words & in Figures
    field("Date of Birth in Words & in Figures :", dob_display, y)
    y += LG

    # In word
    field("     In word :", dob_words, y)
    y += LG

    # Last School Attended & Class
    field("Last School Attended & Class :", last_school, y)
    y += LG

    # Separator + blank gap before Admission
    hline(y, lw=0.5); y += LG + 8

    # Admission Date | Class
    field("Admission Date :", adm_date, y, x1=330)
    field("Class :", last_class, y, x0=335, x1=XR-4)
    y += LG

    # Progress | Gender
    field("Progress :", progress, y, x1=310)
    field("Gender :", gender, y, x0=315, x1=XR-4)
    y += LG

    # Class in Which studying
    field("Class in Which studying and since when (Words & Figures)", class_since, y)
    y += LG

    # Blank continuation line + gap
    c.setStrokeColor(MAROON); c.setLineWidth(0.4)
    c.line(XI, _y(y), XR-4, _y(y))
    y += LG + 8

    # Reason for Leaving
    field("Reason for Leaving :", reason, y)
    y += LG

    # Remarks
    field("Remarks :", remarks, y)
    y += LG

    # Certification
    c.setFont("Helvetica", 8); c.setFillColor(BLACK)
    c.drawString(XI, _y(y) + 2,
                 "Certified that the above informaion is in accordance with "
                 "the school records (General Reg.....)")
    y += LG

    # Date | Month | Year
    field("Date :",  "", y, x1=230)
    field("Month :", "", y, x0=235, x1=390)
    field("Year :",  "", y, x0=395, x1=XR-4)
    y += LG + 10

    # Signature section — 3 bold labels only, no lines, no boxes
    SIG_SIGN  = 30
    SIG_LBL   = 14
    SCW       = (XR - XL) / 3

    # Blank signing space
    y += SIG_SIGN

    # Bold labels centred in each third
    lbl_cy = y + SIG_LBL / 2
    for i, st in enumerate(["Class Teacher", "Clerk", "HM / Principal"]):
        txt(st, XL + i*SCW + SCW/2, lbl_cy, "Helvetica-Bold", 9, align="center")

    y += SIG_LBL + 3

    # Legal notice box
    NFONT = "Helvetica-Oblique"; NSIZE = 7.0
    NPADH = 6; NPADV = 4; NLEAD = NSIZE + 2.5
    NTEXT = ("No Change in any entry in this certificate shall be made except "
             "by the authority issuing it and any infringement of this requirement "
             "is liable to involve the imposition of penalty such as that of rustication.")
    NMAX = (XR - XL) - 2 * NPADH
    c.setFont(NFONT, NSIZE)
    words, nlines, cur = NTEXT.split(), [], ""
    for word in words:
        test = (cur + " " + word).strip()
        if c.stringWidth(test, NFONT, NSIZE) <= NMAX:
            cur = test
        else:
            if cur: nlines.append(cur)
            cur = word
    if cur: nlines.append(cur)
    NBH = NPADV + len(nlines) * NLEAD + NPADV
    c.setStrokeColor(MAROON); c.setLineWidth(0.8)
    c.rect(XL, _y(y + NBH), XR - XL, NBH, stroke=1, fill=0)
    c.setFont(NFONT, NSIZE); c.setFillColor(MAROON)
    for idx, line in enumerate(nlines):
        ly = _y(y + NBH) + NBH - NPADV - (idx + 1) * NLEAD + 2
        c.drawCentredString(XM, ly, line)

    c.save()
