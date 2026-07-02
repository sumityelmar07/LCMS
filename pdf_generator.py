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

import sys as _sys

_BASE_DIR     = os.path.dirname(_sys.executable) if getattr(_sys, 'frozen', False) else os.path.abspath(os.path.dirname(__file__))

# When frozen by PyInstaller (onedir), datas land in _internal\ next to the exe.
# When running as a plain script, templates sit beside this file.
if getattr(_sys, 'frozen', False):
    _TEMPLATE_BASE = os.path.join(_BASE_DIR, "_internal")
else:
    _TEMPLATE_BASE = _BASE_DIR

TEMPLATE_PATH = os.path.join(_TEMPLATE_BASE, "templates", "lc_template.html")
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

    XL  = 8.0          # ~3 mm from page edge — border spans full letterhead width
    XR  = PW - 8.0
    XM  = (XL + XR) / 2
    XI  = XL + 8      # inner content indent
    LG  = 22.0
    RH  = 30.0   # row height — fits 12pt font comfortably
    IDH = 32.0   # ID box row height — fits 16pt boxes with padding

    def _y(t): return PH - t

    c = canvas.Canvas(pdf_path, pagesize=A4)

    # Font sizes
    LBL_SIZE = 12.0  # pre-printed label text — bold
    VAL_SIZE = 12.0  # inserted value text — same size, normal weight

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

    def lbl(s, x, y, align="left"):
        """Pre-printed label — bold, larger font."""
        txt(s, x, y, font="Helvetica-Bold", size=LBL_SIZE, align=align)

    def val(s, x, y, align="left"):
        """Inserted value — normal weight."""
        txt(s, x, y, font="Helvetica", size=VAL_SIZE, align=align)

    def sw(s, font="Helvetica", size=8.5):
        return c.stringWidth(str(s), font, size)

    def frect(y, h, lw=0.7):
        c.setStrokeColor(MAROON); c.setLineWidth(lw)
        c.rect(XL, _y(y + h), XR - XL, h, stroke=1, fill=0)

    def field(label_text, val_text, y, x0=None, x1=None):
        """
        Pre-printed label (bold) + underline + inserted value (normal).
        If the value is too wide it wraps onto a second underlined line.
        """
        if x0 is None: x0 = XI
        if x1 is None: x1 = XR - 4
        # Label — bold
        c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
        c.drawString(x0, _y(y) + 2, str(label_text))
        # Underline starts after label
        ux = x0 + c.stringWidth(str(label_text), "Helvetica-Bold", LBL_SIZE) + 3
        c.setStrokeColor(MAROON); c.setLineWidth(0.5)
        c.line(ux, _y(y), x1, _y(y))
        # Value — normal weight, with word-wrap onto next line
        if val_text:
            c.setFont("Helvetica", VAL_SIZE); c.setFillColor(BLACK)
            val_str   = str(val_text)
            max_w     = x1 - ux - 4          # available width on first line
            full_w    = x1 - x0 - 4          # available width on continuation lines

            if c.stringWidth(val_str, "Helvetica", VAL_SIZE) <= max_w:
                # Fits on one line
                c.drawString(ux + 2, _y(y) + 2, val_str)
            else:
                # Word-wrap: first line starts at ux, continuation lines at x0
                words  = val_str.split()
                lines  = []
                cur    = ""
                limit  = max_w
                for word in words:
                    test = (cur + " " + word).strip()
                    if c.stringWidth(test, "Helvetica", VAL_SIZE) <= limit:
                        cur = test
                    else:
                        if cur:
                            lines.append(cur)
                        cur   = word
                        limit = full_w   # subsequent lines use full width
                if cur:
                    lines.append(cur)

                for idx, line in enumerate(lines):
                    lx = ux + 2 if idx == 0 else x0 + 2
                    ly = y + idx * LG
                    c.drawString(lx, _y(ly) + 2, line)
                    # Draw underline for continuation lines
                    if idx > 0:
                        c.setStrokeColor(MAROON); c.setLineWidth(0.5)
                        c.line(x0, _y(ly), x1, _y(ly))

    def id_row(y, label_text, val_str, n):
        """Full-width bordered row: bold label + n character boxes."""
        frect(y, IDH)
        # True vertical centre: baseline = row_bottom_rl + (IDH - font_size) / 2
        vc = (IDH - LBL_SIZE) / 2
        # Label — bold, vertically centred
        c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
        c.drawString(XI, _y(y + IDH) + vc, str(label_text))
        # Boxes start after label
        lw = XI + c.stringWidth(str(label_text), "Helvetica-Bold", LBL_SIZE) + 4
        BOX = 16; GAP = 2
        n = min(n, int((XR - 8 - lw + GAP) / (BOX + GAP)))
        chars = list(str(val_str or ""))
        # Vertically centre boxes in the row
        bb = _y(y + IDH) + (IDH - BOX) / 2
        c.setStrokeColor(MAROON); c.setLineWidth(0.6)
        for i in range(n):
            bx = lw + i * (BOX + GAP)
            c.rect(bx, bb, BOX, BOX, stroke=1, fill=0)
            if i < len(chars):
                c.setFont("Helvetica", 9); c.setFillColor(BLACK)
                c.drawCentredString(bx + BOX/2, bb + (BOX - 9)/2, chars[i])

    def v(key, default=""):
        return str(data.get(key, default) or default).strip()

    lc_number    = v("lc_number")
    gen_reg      = v("gen_reg")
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
    class_since_2= v("class_since_2")
    reason       = v("reason_leaving")
    remarks      = v("remarks")
    cert_date    = v("cert_date")
    cert_month   = v("cert_month")
    cert_year    = v("cert_year")
    dob_display  = f"{dob}  ({dob_words})" if dob_words else dob

    y = 2.0

    # No outer border — pre-printed letterhead paper has its own border
    # Blank letterhead space — 5.5 cm = 156 pt from top for pre-printed letterhead
    y = 2 + 156

    # LEAVING CERTIFICATE title
    TW = 255; TH = 21; TR = 3; TS = 14
    c.setStrokeColor(MAROON); c.setLineWidth(1.5)
    c.roundRect(XM - TW/2, _y(y + TH), TW, TH, TR, stroke=1, fill=0)
    c.setFont("Helvetica-Bold", TS); c.setFillColor(MAROON)
    c.drawCentredString(XM, _y(y + TH) + (TH - TS)/2, "LEAVING CERTIFICATE")
    y += TH + 3

    # General Reg.No.
    frect(y, RH)
    # True vertical centre: baseline = row_bottom_rl + (RH - font_size) / 2
    vc = (RH - LBL_SIZE) / 2
    # Pre-printed label — bold
    c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
    c.drawString(XI, _y(y + RH) + vc, "General Reg.No.")
    # Gen Reg value — normal weight, after label
    gen_reg_lbl_w = c.stringWidth("General Reg.No.", "Helvetica-Bold", LBL_SIZE)
    gen_reg_x = XI + gen_reg_lbl_w + 4
    # Underline for gen_reg value
    c.setStrokeColor(MAROON); c.setLineWidth(0.5)
    c.line(gen_reg_x, _y(y + RH) + vc - 2, gen_reg_x + 120, _y(y + RH) + vc - 2)
    if gen_reg:
        c.setFont("Helvetica", VAL_SIZE); c.setFillColor(BLACK)
        c.drawString(gen_reg_x + 2, _y(y + RH) + vc, gen_reg)
    lc_lbl = "No. :  "
    lc_lw  = c.stringWidth(lc_lbl, "Helvetica-Bold", LBL_SIZE)
    lc_vw  = c.stringWidth(lc_number, "Helvetica-Bold", 10)
    lc_x   = XR - 5 - lc_vw - lc_lw
    # "No. :" label — bold
    c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
    c.drawString(lc_x, _y(y + RH) + vc, lc_lbl)
    # LC number value — bold red
    c.setFont("Helvetica-Bold", 10); c.setFillColor(RED)
    c.drawString(lc_x + lc_lw, _y(y + RH) + vc, lc_number)
    y += RH

    # ID box rows — PEN No. 11 digits, UID 12 digits
    id_row(y, "PEN No.",                   pen_no,  11); y += IDH
    id_row(y, "U.I.D.No. (Aadhar Card) :", uid_no,  12); y += IDH

    # Gap before Students Full Name
    y += 22

    # Students Full Name — bold label, normal value
    fn_lbl = "Students Full Name :"
    c.setFont("Helvetica-Bold", LBL_SIZE)
    fn_lw  = c.stringWidth(fn_lbl, "Helvetica-Bold", LBL_SIZE)
    fn_x0  = XI + fn_lw + 3
    fn_x1  = XR - 4
    cy     = y + RH/2
    c.setFillColor(BLACK)
    c.drawString(XI, _y(cy) + 2, fn_lbl)
    c.setStrokeColor(MAROON); c.setLineWidth(0.5)
    c.line(fn_x0, _y(cy), fn_x1, _y(cy))
    if full_name:
        c.setFont("Helvetica", VAL_SIZE); c.setFillColor(BLACK)
        fn_max_w = fn_x1 - fn_x0 - 4
        if c.stringWidth(full_name, "Helvetica", VAL_SIZE) <= fn_max_w:
            c.drawString(fn_x0 + 2, _y(cy) + 2, full_name)
        else:
            # Truncate with ellipsis to stay within the name line
            truncated = full_name
            while truncated and c.stringWidth(truncated + "…", "Helvetica", VAL_SIZE) > fn_max_w:
                truncated = truncated[:-1]
            c.drawString(fn_x0 + 2, _y(cy) + 2, truncated + "…")
    y += RH

    # (Name)  (Father Name)  (Surname) sub-labels — italic, no underlines
    SUB_H = 20
    seg   = (fn_x1 - fn_x0) / 3
    c.setFont("Helvetica-Oblique", 8); c.setFillColor(BLACK)
    for i, sub in enumerate(["(Name)", "(Father Name)", "(Surname)"]):
        sx0 = fn_x0 + seg * i
        sx1 = fn_x0 + seg * (i + 1) - 2
        cx  = sx0 + (sx1 - sx0) / 2
        c.drawCentredString(cx, _y(y + 3) + 2, sub)
    y += SUB_H

    # Mother's Name | Nationality | Mother tongue
    field("Mother's Name :", mother_name, y, x1=280)
    # "Nationality :" — bold label
    c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
    c.drawString(285, _y(y) + 2, "Nationality :")
    nat_lbl_w = c.stringWidth("Nationality :", "Helvetica-Bold", LBL_SIZE)
    nat_val_x = 285 + nat_lbl_w + 4
    # INDIAN — bold
    c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
    c.drawString(nat_val_x, _y(y) + 2, nationality.upper())
    nat_val_w = c.stringWidth(nationality.upper(), "Helvetica-Bold", LBL_SIZE)
    # "Mother tongue :" starts 10pt after INDIAN value ends
    mt_x = nat_val_x + nat_val_w + 10
    field("Mother tongue :", mother_tongue, y, x0=mt_x, x1=XR-4)
    y += LG

    # Religion | Caste | Sub Caste
    field("Religion :",  religion,  y, x1=220)
    field("Caste :",     caste,     y, x0=225, x1=370)
    field("Sub Caste :", sub_caste, y, x0=375, x1=XR-4)
    y += LG

    # Place of Birth | Tq.
    field("Place of Birth (Village / City) :", place_birth, y, x1=360)
    field("Taluka :", taluka, y, x0=365, x1=XR-4)
    y += LG

    # Dist. | State | Country : INDIA
    field("Dist.", district, y, x1=230)
    field("State :", state, y, x0=235, x1=390)
    # "Country :" label — bold
    c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
    c.drawString(395, _y(y) + 2, "Country :")
    cx2 = 395 + c.stringWidth("Country :", "Helvetica-Bold", LBL_SIZE) + 3
    # INDIA — bold (fixed pre-printed value)
    c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
    c.drawString(cx2, _y(y) + 2, "INDIA")
    y += LG

    # Date of Birth
    field("Date of Birth in Figures :", dob, y)
    y += LG

    # In word
    field("     In Words :", dob_words, y)
    y += LG

    # Last School Name
    field("Last School Name :", last_school, y)
    y += LG

    # Separator + blank gap before Admission
    hline(y, lw=0.5); y += LG

    # Admission Date | Class
    field("Admission Date :", adm_date, y, x1=330)
    field("Class :", last_class, y, x0=335, x1=XR-4)
    y += LG

    # Progress | Gender
    field("Progress :", progress, y, x1=310)
    field("Gender :", gender, y, x0=315, x1=XR-4)
    y += LG

    # Class in Which studying — always 2 lines
    field("Class in Which Studying and Since When (Words & Figures)", class_since, y)
    y += LG
    # Second line: value or blank underline
    c.setStrokeColor(MAROON); c.setLineWidth(0.4)
    c.line(XI, _y(y), XR-4, _y(y))
    if class_since_2:
        c.setFont("Helvetica", VAL_SIZE); c.setFillColor(BLACK)
        c.drawString(XI + 2, _y(y) + 2, class_since_2)
    y += LG

    # Reason for Leaving
    field("Reason for Leaving :", reason, y)
    y += LG

    # Remarks
    field("Remarks :", remarks, y)
    y += LG

    # Certification — bold pre-printed text
    c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
    c.drawString(XI, _y(y) + 2,
                 "Certified that the above information is in accordance with "
                 "the school records (General Reg.....)")
    y += LG

    # Date | Month | Year
    field("Date :",  cert_date,  y, x1=230)
    field("Month :", cert_month, y, x0=235, x1=390)
    field("Year :",  cert_year,  y, x0=395, x1=XR-4)
    y += LG + 4

    # ── Legal notice box ────────────────────────────────────────────────────
    # All coordinates here are in ReportLab's native bottom-origin system
    # (0 = bottom of page, PH = top of page).  No _y() conversion needed.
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
    NBH = NPADV + len(nlines) * NLEAD + NPADV   # total box height in points

    # Notice box: bottom edge sits 18 pt above page bottom, grows upward
    NB_BOTTOM = 18.0                 # pt from page bottom
    NB_TOP    = NB_BOTTOM + NBH      # pt from page bottom (top of box)

    c.setStrokeColor(MAROON); c.setLineWidth(0.8)
    c.rect(XL + 2, NB_BOTTOM, XR - XL - 4, NBH, stroke=1, fill=0)
    c.setFont(NFONT, NSIZE); c.setFillColor(MAROON)
    for idx, line in enumerate(nlines):
        # lines fill from top of box downward
        ly = NB_TOP - NPADV - (idx + 1) * NLEAD + 2
        c.drawCentredString(XM, ly, line)

    # ── Signature section ────────────────────────────────────────────────────
    # Pinned just above the notice box
    SCW = (XR - XL) / 3
    SIG_BOTTOM = NB_TOP + 30         # 30 pt gap above notice box (space for signature)
    sig_labels = ["Class Teacher", "Clerk", "HM / Principal"]
    for i, st in enumerate(sig_labels):
        cx_sig = XL + i * SCW + SCW / 2
        c.setFont("Helvetica-Bold", LBL_SIZE); c.setFillColor(BLACK)
        c.drawCentredString(cx_sig, SIG_BOTTOM, st)

    c.save()
