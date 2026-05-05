"""
ui/search_window.py
Full-featured Search window for the LCMS.

Features
--------
- Search bar accepts name OR LC number (live-search on keypress)
- Results table with sortable columns
- Single-click to preview, double-click / Load button to populate form
- Reprint LC button regenerates PDF for selected record
- Record count display
- Keyboard shortcuts: Enter to search, Escape to close
"""

import tkinter as tk
from tkinter import ttk, messagebox
import database as db
from pdf_generator import generate_pdf

# ── Colours ───────────────────────────────────────────────────────────────────
BG          = "#f5f5f5"
BG_WHITE    = "#ffffff"
BG_HEADER   = "#1a3c5e"
BG_PREVIEW  = "#f0f4f8"
BTN_LOAD    = "#2b6cb0"
BTN_REPRINT = "#276749"
BTN_CLOSE   = "#718096"
FG_WHITE    = "#ffffff"
FG_DARK     = "#1a202c"
FG_MID      = "#4a5568"
FG_ACCENT   = "#2b6cb0"
BORDER      = "#cbd5e0"

FN  = ("Helvetica", 10)
FB  = ("Helvetica", 10, "bold")
FSB = ("Helvetica", 9)
FHT = ("Helvetica", 10, "bold")

# Treeview columns: (id, heading, width, anchor)
COLUMNS = [
    ("lc_number",    "LC Number",    110, "center"),
    ("full_name",    "Full Name",    170, "w"),
    ("father_name",  "Father Name",  150, "w"),
    ("dob",          "Date of Birth", 95, "center"),
    ("last_class",   "Last Class",    90, "center"),
    ("admission_date","Admission",    90, "center"),
    ("leaving_date", "Leaving Date",  95, "center"),
]


# =============================================================================
# Public entry point
# =============================================================================

def open_search_window(parent_form):
    """
    Open the Search window.

    Parameters
    ----------
    parent_form : StudentForm
        The main form instance. Used to populate fields when a record
        is loaded.
    """
    win = SearchWindow(parent_form)
    win.focus()


# =============================================================================
# SearchWindow
# =============================================================================

class SearchWindow(tk.Toplevel):

    def __init__(self, parent_form):
        super().__init__()
        self._form       = parent_form
        self._rows       = []          # current result set (sqlite3.Row list)
        self._sort_col   = None        # currently sorted column id
        self._sort_asc   = True

        self.title("Search Records — LCMS")
        self.geometry("1000x580")
        self.minsize(800, 480)
        self.configure(bg=BG)
        self.grab_set()

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_search_bar()   # row 0
        self._build_results()      # row 1
        self._build_preview()      # row 2
        self._build_buttons()      # row 3

        # Keyboard shortcuts
        self.bind("<Escape>", lambda _: self.destroy())
        self.bind("<Return>", lambda _: self._do_search())

        # Load all records on open
        self._do_search()

    # =========================================================================
    # ROW 0 — Search bar
    # =========================================================================

    def _build_search_bar(self):
        bar = tk.Frame(self, bg=BG_HEADER, pady=10)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        tk.Label(bar, text="🔍  Search Records",
                 font=("Helvetica", 13, "bold"),
                 fg=FG_WHITE, bg=BG_HEADER
                 ).grid(row=0, column=0, padx=(16, 20))

        # Search entry
        self._search_var = tk.StringVar()
        self._search_entry = tk.Entry(
            bar, textvariable=self._search_var,
            font=("Helvetica", 11),
            bg=BG_WHITE, fg=FG_DARK,
            relief="solid", bd=1,
        )
        self._search_entry.grid(row=0, column=1, sticky="ew",
                                padx=(0, 10), ipady=4)
        self._search_entry.focus_set()

        # Hint label
        tk.Label(bar, text="Search by name or LC number",
                 font=("Helvetica", 8), fg="#a0aec0", bg=BG_HEADER
                 ).grid(row=1, column=1, sticky="w", padx=(0, 10))

        # Buttons
        btn_frame = tk.Frame(bar, bg=BG_HEADER)
        btn_frame.grid(row=0, column=2, padx=(0, 16))

        tk.Button(btn_frame, text="Search", width=10,
                  command=self._do_search,
                  font=FHT, bg="#2b6cb0", fg=FG_WHITE,
                  relief="flat", cursor="hand2", pady=4
                  ).grid(row=0, column=0, padx=(0, 6))

        tk.Button(btn_frame, text="Show All", width=10,
                  command=self._show_all,
                  font=FHT, bg="#4a5568", fg=FG_WHITE,
                  relief="flat", cursor="hand2", pady=4
                  ).grid(row=0, column=1)

        # Live search on keypress (after 300 ms idle)
        self._after_id = None
        self._search_var.trace_add("write", self._on_search_change)

    # =========================================================================
    # ROW 1 — Results treeview
    # =========================================================================

    def _build_results(self):
        frame = tk.Frame(self, bg=BG)
        frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(10, 0))
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # Record count label
        self._count_var = tk.StringVar(value="")
        tk.Label(frame, textvariable=self._count_var,
                 font=("Helvetica", 9), fg=FG_MID, bg=BG, anchor="w"
                 ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        # Treeview
        col_ids = [c[0] for c in COLUMNS]
        self._tree = ttk.Treeview(
            frame, columns=col_ids,
            show="headings", selectmode="browse",
        )

        for col_id, heading, width, anchor in COLUMNS:
            self._tree.heading(
                col_id, text=heading,
                command=lambda c=col_id: self._sort_by(c),
            )
            self._tree.column(col_id, width=width, anchor=anchor,
                              minwidth=60)

        # Alternating row colours
        self._tree.tag_configure("odd",  background="#ffffff")
        self._tree.tag_configure("even", background="#f7fafc")

        vsb = ttk.Scrollbar(frame, orient="vertical",
                            command=self._tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal",
                            command=self._tree.xview)
        self._tree.configure(yscrollcommand=vsb.set,
                             xscrollcommand=hsb.set)

        self._tree.grid(row=1, column=0, sticky="nsew")
        vsb.grid(row=1, column=1, sticky="ns")
        hsb.grid(row=2, column=0, sticky="ew")

        # Events
        self._tree.bind("<<TreeviewSelect>>", self._on_select)
        self._tree.bind("<Double-1>",         lambda _: self._load_record())

    # =========================================================================
    # ROW 2 — Preview panel
    # =========================================================================

    def _build_preview(self):
        frame = tk.Frame(self, bg=BG_PREVIEW, relief="solid", bd=1)
        frame.grid(row=2, column=0, sticky="ew", padx=12, pady=(8, 0))
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(3, weight=1)
        frame.grid_columnconfigure(5, weight=1)

        tk.Label(frame, text="Selected Record Preview",
                 font=("Helvetica", 8, "bold"),
                 fg=FG_ACCENT, bg=BG_PREVIEW
                 ).grid(row=0, column=0, columnspan=6,
                        sticky="w", padx=10, pady=(6, 2))

        preview_fields = [
            ("LC No",       "lc_number"),
            ("Name",        "full_name"),
            ("Father",      "father_name"),
            ("DOB",         "dob"),
            ("Admission",   "admission_date"),
            ("Last Class",  "last_class"),
        ]

        self._preview_vars = {}
        for idx, (label, key) in enumerate(preview_fields):
            col = (idx % 3) * 2
            row = 1 + idx // 3
            tk.Label(frame, text=f"{label}:",
                     font=("Helvetica", 8, "bold"),
                     fg=FG_MID, bg=BG_PREVIEW
                     ).grid(row=row, column=col, sticky="w",
                            padx=(10, 4), pady=3)
            var = tk.StringVar()
            tk.Label(frame, textvariable=var,
                     font=("Helvetica", 8),
                     fg=FG_DARK, bg=BG_PREVIEW, anchor="w"
                     ).grid(row=row, column=col + 1, sticky="ew",
                            padx=(0, 16), pady=3)
            self._preview_vars[key] = var

        tk.Frame(frame, bg=BG_PREVIEW, height=6).grid(
            row=3, column=0, columnspan=6)

    # =========================================================================
    # ROW 3 — Action buttons
    # =========================================================================

    def _build_buttons(self):
        bar = tk.Frame(self, bg="#e2e8f0")
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_columnconfigure((0, 1, 2, 3), weight=1)

        specs = [
            ("📋  Load to Form",  BTN_LOAD,    self._load_record),
            ("🖨  Reprint LC",    BTN_REPRINT, self._reprint_lc),
            ("✖  Close",         BTN_CLOSE,   self.destroy),
        ]
        for col, (text, bg, cmd) in enumerate(specs):
            tk.Button(bar, text=text, command=cmd,
                      font=FHT, bg=bg, fg=FG_WHITE,
                      activebackground=bg, relief="flat",
                      cursor="hand2", padx=20, pady=10
                      ).grid(row=0, column=col,
                             padx=10, pady=8, sticky="ew")

    # =========================================================================
    # Search logic
    # =========================================================================

    def _on_search_change(self, *_):
        """Debounce: run search 350 ms after the user stops typing."""
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(350, self._do_search)

    def _do_search(self):
        query = self._search_var.get().strip()
        self._rows = db.search_record(query)
        self._populate_tree(self._rows)

    def _show_all(self):
        self._search_var.set("")
        self._rows = db.search_record("")
        self._populate_tree(self._rows)

    def _populate_tree(self, rows: list):
        self._tree.delete(*self._tree.get_children())
        for idx, row in enumerate(rows):
            tag = "even" if idx % 2 == 0 else "odd"
            self._tree.insert(
                "", "end",
                iid=row["lc_number"],
                tags=(tag,),
                values=(
                    row["lc_number"],
                    row["full_name"],
                    row["father_name"],
                    row["dob"],
                    row["last_class"],
                    row["admission_date"],
                    row["leaving_date"],
                ),
            )
        count = len(rows)
        noun  = "record" if count == 1 else "records"
        self._count_var.set(f"{count} {noun} found")
        self._clear_preview()

    # =========================================================================
    # Column sort
    # =========================================================================

    def _sort_by(self, col_id: str):
        """Toggle sort direction on the clicked column."""
        if self._sort_col == col_id:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col_id
            self._sort_asc = True

        # Sort the current row list
        def key_fn(row):
            val = row[col_id] or ""
            return val.lower()

        self._rows = sorted(self._rows, key=key_fn,
                            reverse=not self._sort_asc)
        self._populate_tree(self._rows)

        # Update heading to show sort indicator
        for c_id, heading, _, _ in COLUMNS:
            indicator = ""
            if c_id == self._sort_col:
                indicator = "  ▲" if self._sort_asc else "  ▼"
            self._tree.heading(c_id, text=heading + indicator)

    # =========================================================================
    # Selection / preview
    # =========================================================================

    def _on_select(self, _event=None):
        sel = self._tree.selection()
        if not sel:
            self._clear_preview()
            return
        rec = db.get_by_lc_number(sel[0])
        if not rec:
            return
        for key, var in self._preview_vars.items():
            var.set(rec[key] or "—")

    def _clear_preview(self):
        for var in self._preview_vars.values():
            var.set("")

    def _selected_record(self):
        """Return the selected sqlite3.Row or None, with a warning if empty."""
        sel = self._tree.selection()
        if not sel:
            messagebox.showinfo("No Selection",
                                "Please select a record from the list first.",
                                parent=self)
            return None
        rec = db.get_by_lc_number(sel[0])
        if not rec:
            messagebox.showerror("Error",
                                 "Record not found in database.",
                                 parent=self)
        return rec

    # =========================================================================
    # Actions
    # =========================================================================

    def _load_record(self):
        """Load selected record into the main form and close this window."""
        rec = self._selected_record()
        if rec is None:
            return
        for key in self._form._vars:
            self._form.set(key, rec[key] if key in rec.keys() else "")
        self.destroy()

    def _reprint_lc(self):
        """Regenerate the PDF for the selected record without opening the form."""
        rec = self._selected_record()
        if rec is None:
            return
        try:
            path = generate_pdf(dict(rec))
            messagebox.showinfo(
                "LC Reprinted",
                f"Certificate saved to:\n{path}",
                parent=self,
            )
        except FileNotFoundError as exc:
            messagebox.showerror("Template Missing", str(exc), parent=self)
        except RuntimeError as exc:
            messagebox.showerror("No PDF Library", str(exc), parent=self)
        except Exception as exc:
            messagebox.showerror("PDF Error", str(exc), parent=self)
