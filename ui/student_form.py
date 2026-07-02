"""
ui/student_form.py
Tkinter UI — pure grid layout throughout.

Window structure
----------------
root  (grid_rowconfigure 0 weight=1, grid_columnconfigure 0 weight=1)
 └── StudentForm  row=0 col=0  sticky=nsew
       row 0 → header bar        (fixed height)
       row 1 → canvas + scrollbar (weight=1, expands)
       row 2 → button bar        (fixed height)

The canvas holds one child frame (form_frame).
All 5 sections are built directly inside form_frame.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import database as db
from pdf_generator import generate_pdf
from date_utils import date_to_words_safe
from ui.search_window import open_search_window
from ui.preview_window import open_preview

# ── Colours ───────────────────────────────────────────────────────────────────
BG_ROOT     = "#f5f5f5"
BG_SECTION  = "#ffffff"
BG_HEADER   = "#1a3c5e"
BG_TITLE    = "#1a3c5e"
BG_BTN_SAVE = "#2b6cb0"
BG_BTN_GEN  = "#276749"
BG_BTN_SRCH = "#744210"
BG_BTN_CLR  = "#718096"
FG_WHITE    = "#ffffff"
FG_DARK     = "#1a202c"
FG_LABEL    = "#2d3748"
BORDER_CLR  = "#cbd5e0"

# ── Fonts ─────────────────────────────────────────────────────────────────────
FN  = ("Helvetica", 10)          # normal
FB  = ("Helvetica", 10, "bold")  # bold
FS  = ("Helvetica", 11, "bold")  # section title
FH  = ("Helvetica", 16, "bold")  # header
FSB = ("Helvetica", 9)           # sub-header
FHT = ("Helvetica", 10, "bold")  # button

RELIGIONS = ["", "Hindu", "Muslim", "Christian", "Sikh",
             "Buddhist", "Jain", "Parsi", "Other"]
CASTES    = ["", "General", "OBC", "SC", "ST", "NT", "SBC", "Other"]


# =============================================================================
# StudentForm
# =============================================================================

class StudentForm(tk.Frame):

    def __init__(self, parent):
        super().__init__(parent, bg=BG_ROOT)
        self._vars = {}          # key → StringVar or tk.Text

        # Expand to fill root
        self.grid(row=0, column=0, sticky="nsew")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)   # header  – fixed
        self.grid_rowconfigure(1, weight=1)   # canvas  – expands
        self.grid_rowconfigure(2, weight=0)   # buttons – fixed

        self._build_header()
        self._build_scroll_area()
        self._build_button_bar()

    # =========================================================================
    # ROW 0 — Header
    # =========================================================================

    def _build_header(self):
        hdr = tk.Frame(self, bg=BG_HEADER)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(0, weight=1)

        tk.Label(hdr,
                 text="Leaving Certificate Management System",
                 font=FH, fg=FG_WHITE, bg=BG_HEADER,
                 pady=10).grid(row=0, column=0)
        tk.Label(hdr,
                 text="School Record Office  ·  Student Database",
                 font=FSB, fg="#a0aec0", bg=BG_HEADER,
                 pady=3).grid(row=1, column=0)

    # =========================================================================
    # ROW 1 — Scrollable canvas
    # =========================================================================

    def _build_scroll_area(self):
        # Container for canvas + scrollbar
        container = tk.Frame(self, bg=BG_ROOT)
        container.grid(row=1, column=0, sticky="nsew")
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Canvas
        self._canvas = tk.Canvas(container, bg=BG_ROOT,
                                 highlightthickness=0)
        self._canvas.grid(row=0, column=0, sticky="nsew")

        # Vertical scrollbar
        vsb = ttk.Scrollbar(container, orient="vertical",
                            command=self._canvas.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self._canvas.configure(yscrollcommand=vsb.set)

        # form_frame — the ONE frame that lives inside the canvas
        self.form_frame = tk.Frame(self._canvas, bg=BG_ROOT)
        self.form_frame.grid_columnconfigure(0, weight=1)

        # Attach form_frame to canvas
        self._canvas_window = self._canvas.create_window(
            (0, 0),
            window=self.form_frame,
            anchor="nw"
        )

        # Whenever form_frame changes size → update scrollregion
        self.form_frame.bind("<Configure>", self._update_scrollregion)

        # Whenever canvas changes width → stretch form_frame to match
        self._canvas.bind("<Configure>", self._on_canvas_configure)

        # Mouse wheel
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Build all 5 sections inside form_frame
        self._build_sections()

    def _update_scrollregion(self, event=None):
        self._canvas.configure(
            scrollregion=self._canvas.bbox("all")
        )

    def _on_canvas_configure(self, event):
        # Make form_frame exactly as wide as the canvas
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # =========================================================================
    # Sections — all built inside self.form_frame
    # =========================================================================

    def _build_sections(self):
        sections = [
            ("SECTION 1 : Student Information", self._section_student),
            ("SECTION 2 : Personal Details",    self._section_personal),
            ("SECTION 3 : Birth Details",       self._section_birth),
            ("SECTION 4 : Academic Details",    self._section_academic),
            ("SECTION 5 : Other Details",       self._section_other),
        ]

        for idx, (title, builder) in enumerate(sections):
            # Section wrapper (border effect)
            wrapper = tk.Frame(self.form_frame, bg=BORDER_CLR)
            wrapper.grid(row=idx, column=0,
                         sticky="ew", padx=20, pady=(12, 0))
            wrapper.grid_columnconfigure(0, weight=1)

            # Blue title bar
            title_bar = tk.Frame(wrapper, bg=BG_TITLE)
            title_bar.grid(row=0, column=0, sticky="ew")
            title_bar.grid_columnconfigure(0, weight=1)
            tk.Label(title_bar, text=title, font=FS,
                     fg=FG_WHITE, bg=BG_TITLE,
                     padx=14, pady=7,
                     anchor="w").grid(row=0, column=0, sticky="ew")

            # White content card
            card = tk.Frame(wrapper, bg=BG_SECTION, padx=18, pady=12)
            card.grid(row=1, column=0, sticky="ew")
            card.grid_columnconfigure(1, weight=1)
            card.grid_columnconfigure(3, weight=1)

            builder(card)

        # Bottom padding row
        tk.Frame(self.form_frame, bg=BG_ROOT, height=16).grid(
            row=len(sections), column=0)

    # ── Section 1 : Student Information ──────────────────────────────────────

    def _section_student(self, card):
        # Row 0 : LC Number (read-only) | General Reg. No. (editable)
        _lbl(card, "LC Number", 0, 0)
        lc_var = tk.StringVar(value=db.generate_lc_number())
        tk.Entry(card, textvariable=lc_var, font=FN,
                 bg="#edf2f7", fg=FG_DARK, relief="solid", bd=1,
                 width=22, state="readonly"
                 ).grid(row=0, column=1, sticky="w", padx=(0, 10), pady=6)
        self._vars["lc_number"] = lc_var

        _lbl(card, "General Reg. No.", 0, 2)
        gen_reg_var = tk.StringVar()
        tk.Entry(card, textvariable=gen_reg_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=22
                 ).grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=6)
        self._vars["gen_reg"] = gen_reg_var

        _field(card, self._vars, "Full Name",   "full_name",   1)
        _field(card, self._vars, "Mother Name", "mother_name", 2)

        # PEN No. (11 digits) | UID No. (12 digits)
        _lbl(card, "PEN No. (11 digits)", 3, 0)
        pen_var = tk.StringVar()
        pen_entry = tk.Entry(card, textvariable=pen_var, font=FN,
                             bg="white", fg=FG_DARK, relief="solid", bd=1,
                             width=16)
        pen_entry.grid(row=3, column=1, sticky="w", padx=(0, 10), pady=6)
        # Limit to 11 digits
        def _validate_pen(P):
            return P.isdigit() and len(P) <= 11 or P == ""
        pen_entry.config(validate="key",
                         validatecommand=(card.register(_validate_pen), "%P"))
        self._vars["pen_no"] = pen_var

        _lbl(card, "UID / Aadhar (12 digits)", 3, 2)
        uid_var = tk.StringVar()
        uid_entry = tk.Entry(card, textvariable=uid_var, font=FN,
                             bg="white", fg=FG_DARK, relief="solid", bd=1,
                             width=16)
        uid_entry.grid(row=3, column=3, sticky="ew", padx=(0, 10), pady=6)
        # Limit to 12 digits
        def _validate_uid(P):
            return P.isdigit() and len(P) <= 12 or P == ""
        uid_entry.config(validate="key",
                         validatecommand=(card.register(_validate_uid), "%P"))
        self._vars["uid_no"] = uid_var

    # ── Section 2 : Personal Details ─────────────────────────────────────────

    def _section_personal(self, card):
        # Row 0 : DOB  |  Nationality
        _lbl(card, "Date of Birth", 0, 0)
        dob_var = tk.StringVar()
        tk.Entry(card, textvariable=dob_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=14
                 ).grid(row=0, column=1, sticky="w", padx=(0, 4), pady=6)
        tk.Label(card, text="DD/MM/YYYY", font=("Helvetica", 8),
                 fg="#718096", bg=BG_SECTION
                 ).grid(row=0, column=1, sticky="e", padx=(0, 10))
        self._vars["dob"] = dob_var

        _lbl(card, "Nationality", 0, 2)
        nat_var = tk.StringVar(value="Indian")
        tk.Entry(card, textvariable=nat_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=18
                 ).grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=6)
        self._vars["nationality"] = nat_var

        # Row 1 : DOB in Words (auto-filled)
        _lbl(card, "DOB in Words", 1, 0)
        dob_words_var = tk.StringVar()
        tk.Entry(card, textvariable=dob_words_var, font=FN,
                 bg="#edf2f7", fg=FG_DARK, relief="solid", bd=1,
                 state="readonly"
                 ).grid(row=1, column=1, columnspan=3,
                        sticky="ew", padx=(0, 10), pady=6)
        self._vars["dob_words"] = dob_words_var

        def _on_dob(*_):
            w = date_to_words_safe(dob_var.get().strip())
            if w:
                dob_words_var.set(w)
        dob_var.trace_add("write", _on_dob)

        # Row 2 : Religion  |  Caste
        _lbl(card, "Religion", 2, 0)
        rel_var = tk.StringVar()
        ttk.Combobox(card, textvariable=rel_var, values=RELIGIONS,
                     font=FN, state="readonly", width=18
                     ).grid(row=2, column=1, sticky="ew",
                            padx=(0, 10), pady=6)
        self._vars["religion"] = rel_var

        _lbl(card, "Caste", 2, 2)
        caste_var = tk.StringVar()
        tk.Entry(card, textvariable=caste_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=18
                 ).grid(row=2, column=3, sticky="ew",
                        padx=(0, 10), pady=6)
        self._vars["caste"] = caste_var

        # Row 3 : Sub Caste  |  Mother Tongue
        _field(card, self._vars, "Sub Caste",     "sub_caste",     3, col_l=0, col_e=1)
        _field(card, self._vars, "Mother Tongue", "mother_tongue", 3, col_l=2, col_e=3)

    # ── Section 3 : Birth Details ─────────────────────────────────────────────

    def _section_birth(self, card):
        _field(card, self._vars, "Place of Birth", "place_of_birth", 0)
        _field(card, self._vars, "Taluka",          "taluka",         1)
        _field(card, self._vars, "District",        "district",       2)
        _field(card, self._vars, "State",           "state",          3)

    # ── Section 4 : Academic Details ─────────────────────────────────────────

    def _section_academic(self, card):
        # Row 0 : Admission Date only
        _lbl(card, "Admission Date", 0, 0)
        adm_var = tk.StringVar()
        tk.Entry(card, textvariable=adm_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=14
                 ).grid(row=0, column=1, sticky="w", padx=(0, 4), pady=6)
        tk.Label(card, text="DD/MM/YYYY", font=("Helvetica", 8),
                 fg="#718096", bg=BG_SECTION
                 ).grid(row=0, column=1, sticky="e", padx=(0, 10))
        self._vars["admission_date"] = adm_var

        # Row 1 : Class  |  Last School Name
        _field(card, self._vars, "Class",           "last_class",  1, col_l=0, col_e=1)
        _field(card, self._vars, "Last School Name", "last_school", 1, col_l=2, col_e=3)

        # Row 2 : Progress  |  Gender
        _field(card, self._vars, "Progress", "progress", 2, col_l=0, col_e=1)
        _field(card, self._vars, "Gender",   "gender",   2, col_l=2, col_e=3)

        # Row 3 : Class Since When line 1 (full width)
        _field(card, self._vars, "Class Since When (Words & Figures)",
               "class_since", 3, col_l=0, col_e=1, colspan=3)

        # Row 4 : Class Since When line 2 (continuation)
        _field(card, self._vars, "Class Since When (Line 2)",
               "class_since_2", 4, col_l=0, col_e=1, colspan=3)
    # ── Section 5 : Other Details ─────────────────────────────────────────────

    def _section_other(self, card):
        _field(card, self._vars, "Reason for Leaving", "reason_leaving", 0)

        _lbl(card, "Remarks", 1, 0)
        txt = tk.Text(card, font=FN, bg="white", fg=FG_DARK,
                      relief="solid", bd=1, height=3, wrap="word")
        txt.grid(row=1, column=1, columnspan=3,
                 sticky="ew", padx=(0, 10), pady=6)
        self._vars["remarks"] = txt

        # Row 2 : Date | Month | Year  (for the certification line at bottom of LC)
        _lbl(card, "Date", 2, 0)
        date_var = tk.StringVar()
        tk.Entry(card, textvariable=date_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=10
                 ).grid(row=2, column=1, sticky="w", padx=(0, 10), pady=6)
        self._vars["cert_date"] = date_var

        _lbl(card, "Month", 2, 2)
        month_var = tk.StringVar()
        tk.Entry(card, textvariable=month_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=14
                 ).grid(row=2, column=3, sticky="ew", padx=(0, 10), pady=6)
        self._vars["cert_month"] = month_var

        _lbl(card, "Year", 3, 0)
        year_var = tk.StringVar()
        tk.Entry(card, textvariable=year_var, font=FN,
                 bg="white", fg=FG_DARK, relief="solid", bd=1,
                 width=10
                 ).grid(row=3, column=1, sticky="w", padx=(0, 10), pady=6)
        self._vars["cert_year"] = year_var

    # =========================================================================
    # ROW 2 — Button bar
    # =========================================================================

    def _build_button_bar(self):
        bar = tk.Frame(self, bg="#e2e8f0")
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_columnconfigure((0, 1, 2, 3), weight=1)

        specs = [
            ("💾  Save Record",   BG_BTN_SAVE, lambda: _action_save(self)),
            ("📄  Generate LC",   BG_BTN_GEN,  lambda: _action_generate(self)),
            ("🔍  Search Record", BG_BTN_SRCH, lambda: _action_search(self)),
            ("✖  Clear Form",    BG_BTN_CLR,  lambda: _action_clear(self)),
        ]
        for col, (text, bg, cmd) in enumerate(specs):
            tk.Button(bar, text=text, command=cmd,
                      font=FHT, bg=bg, fg=FG_WHITE,
                      activebackground=bg, relief="flat",
                      cursor="hand2", padx=16, pady=10
                      ).grid(row=0, column=col,
                             padx=10, pady=8, sticky="ew")

    # =========================================================================
    # Public accessors
    # =========================================================================

    def get(self, key: str) -> str:
        w = self._vars.get(key)
        if w is None:
            return ""
        if isinstance(w, tk.Text):
            return w.get("1.0", "end-1c").strip()
        return w.get().strip()

    def set(self, key: str, value: str):
        w = self._vars.get(key)
        if w is None:
            return
        if isinstance(w, tk.Text):
            w.delete("1.0", "end")
            if value:
                w.insert("1.0", value)
        else:
            w.set(value)

    def collect(self) -> dict:
        return {k: self.get(k) for k in self._vars}

    def clear(self):
        """Reset all form fields to empty, restore defaults, advance LC number."""
        for key in self._vars:
            self.set(key, "")
        # Restore defaults
        self.set("nationality", "Indian")
        # Advance LC number to next available
        lc_var = self._vars.get("lc_number")
        if isinstance(lc_var, tk.StringVar):
            lc_var.set(db.generate_lc_number())


# =============================================================================
# Shared widget helpers
# =============================================================================

def _lbl(parent, text, row, col):
    """Standard label — left-aligned, consistent style."""
    tk.Label(parent, text=text, font=("Helvetica", 10),
             fg=FG_LABEL, bg=BG_SECTION, anchor="w"
             ).grid(row=row, column=col,
                    sticky="w", padx=(4, 10), pady=6)


def _field(parent, vars_dict, label, key, row,
           col_l=0, col_e=1, colspan=1):
    """Label + Entry pair. Entry expands horizontally."""
    _lbl(parent, label, row, col_l)
    var = tk.StringVar()
    tk.Entry(parent, textvariable=var, font=("Helvetica", 10),
             bg="white", fg=FG_DARK, relief="solid", bd=1
             ).grid(row=row, column=col_e, columnspan=colspan,
                    sticky="ew", padx=(0, 10), pady=6)
    vars_dict[key] = var


# =============================================================================
# Button actions
# =============================================================================

# All fields that must be filled before saving / generating
_REQUIRED_FIELDS = [
    ("full_name",       "Full Name"),
    ("mother_name",     "Mother Name"),
    ("dob",             "Date of Birth"),
    ("dob_words",       "Date of Birth in Words"),
    ("nationality",     "Nationality"),
    ("religion",        "Religion"),
    ("caste",           "Caste"),
    ("place_of_birth",  "Place of Birth"),
    ("taluka",          "Taluka"),
    ("district",        "District"),
    ("state",           "State"),
    ("admission_date",  "Admission Date"),
    ("last_class",      "Class"),
    ("reason_leaving",  "Reason for Leaving"),
]


def _collect(form: "StudentForm") -> dict:
    """
    Read every form field into a plain dict.
    Keys match the database column names exactly.
    """
    return {key: form.get(key) for key in form._vars}


def _validate(form: "StudentForm") -> dict | None:
    """
    Collect form data and check required fields.
    Returns the data dict on success, None on failure.
    """
    data = _collect(form)

    missing = []
    for key, label in _REQUIRED_FIELDS:
        if not data.get(key, "").strip():
            missing.append(label)

    if missing:
        messagebox.showwarning(
            "Required Fields Missing",
            "Please fill in the following fields before saving:\n\n"
            + "\n".join(f"   •  {m}" for m in missing)
        )
        return None

    return data


def _action_save(form: "StudentForm"):
    """
    Save Record button handler.

    Flow:
      1. Collect all field values from the form
      2. Validate required fields (Full Name, DOB, Admission Date)
      3. Call db.insert_record(data)
      4. Show success or error popup
      5. Clear the form and advance LC number on success
    """
    # Step 1 + 2 — collect & validate
    data = _validate(form)
    if data is None:
        return                          # validation failed — popup already shown

    # Step 3 — persist to database
    ok, msg = db.insert_record(data)

    # Step 4 — feedback popup
    if ok:
        messagebox.showinfo("Record Saved", "Record Saved Successfully")

        # Step 5 — clear form and generate next LC number
        form.clear()
    else:
        messagebox.showerror("Save Failed", msg)


def _action_generate(form: "StudentForm"):
    """
    Generate LC button handler.

    Flow:
      1. Validate required fields
      2. Save record to database (upsert)
      3. Open preview window — user reviews the certificate
      4. User clicks Download to save the PDF
    """
    data = _validate(form)
    if data is None:
        return

    # Save to DB first
    ok, msg = db.insert_record(data)
    if not ok:
        messagebox.showerror("Save Failed", msg)
        return

    # Open preview window (generates temp PDF internally)
    try:
        open_preview(data, parent=form.winfo_toplevel())
    except FileNotFoundError as exc:
        messagebox.showerror("Template Missing", str(exc))
    except RuntimeError as exc:
        messagebox.showerror("No PDF Library", str(exc))
    except Exception as exc:
        messagebox.showerror("PDF Error", str(exc))


def _action_search(form: "StudentForm"):
    """Open the dedicated Search window."""
    open_search_window(form)


def _action_clear(form: "StudentForm"):
    """Clear Form button — resets all fields."""
    form.clear()
