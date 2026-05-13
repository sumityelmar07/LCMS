"""
ui/preview_window.py
PDF Preview Window — shows a rendered preview of the LC before downloading.

Flow:
  1. Generate PDF to a temp file
  2. Convert first page to a PIL Image using pdf2image (if available)
     OR fall back to a text-based summary preview
  3. Show in a scrollable Tkinter canvas
  4. "Download / Save" button copies the temp file to the generated/ folder
"""

import os
import shutil
import tempfile
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ── Colours ───────────────────────────────────────────────────────────────────
BG          = "#f5f5f5"
BG_HEADER   = "#1a3c5e"
BTN_DL      = "#276749"
BTN_CLOSE   = "#718096"
FG_WHITE    = "#ffffff"
FG_DARK     = "#1a202c"
FG_MID      = "#4a5568"
FHT         = ("Helvetica", 10, "bold")
FN          = ("Helvetica", 10)


def open_preview(data: dict, parent=None):
    """
    Generate a temp PDF from `data`, show a preview window,
    and let the user download it.

    Parameters
    ----------
    data   : dict   — student data dict (same as passed to generate_pdf)
    parent : widget — optional parent window
    """
    from pdf_generator import generate_pdf
    import tempfile, os

    # Generate to a temp file first
    tmp_dir  = tempfile.mkdtemp()
    tmp_path = os.path.join(tmp_dir, "preview_lc.pdf")

    try:
        # generate_pdf writes to generated/ — we override by patching the path
        _generate_to_path(data, tmp_path)
    except Exception as exc:
        messagebox.showerror("PDF Error",
                             f"Could not generate preview:\n{exc}")
        return

    PreviewWindow(tmp_path, data, parent)


def _generate_to_path(data: dict, pdf_path: str):
    """Call _write_with_reportlab directly with a custom output path."""
    from pdf_generator import _write_with_reportlab
    _write_with_reportlab(data, pdf_path)


# =============================================================================
# PreviewWindow
# =============================================================================

class PreviewWindow(tk.Toplevel):

    def __init__(self, pdf_path: str, data: dict, parent=None):
        super().__init__(parent)
        self._pdf_path = pdf_path
        self._data     = data

        self.title("LC Preview — Review before Downloading")
        self.geometry("700x860")
        self.minsize(600, 700)
        self.configure(bg=BG)
        self.grab_set()

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_preview_area()
        self._build_buttons()

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self):
        hdr = tk.Frame(self, bg=BG_HEADER, pady=8)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(0, weight=1)
        tk.Label(hdr, text="📄  Leaving Certificate Preview",
                 font=("Helvetica", 13, "bold"),
                 fg=FG_WHITE, bg=BG_HEADER).grid(row=0, column=0)
        tk.Label(hdr,
                 text="Review the certificate below, then click Download to save.",
                 font=("Helvetica", 9), fg="#a0aec0", bg=BG_HEADER
                 ).grid(row=1, column=0)

    # ── Preview area ──────────────────────────────────────────────────────────

    def _build_preview_area(self):
        container = tk.Frame(self, bg=BG)
        container.grid(row=1, column=0, sticky="nsew", padx=10, pady=8)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Try to render PDF as image
        img = self._render_pdf_image()

        if img is not None:
            # Image preview via PIL/pdf2image
            self._show_image_preview(container, img)
        else:
            # Fallback: text summary
            self._show_text_preview(container)

    def _render_pdf_image(self):
        """
        Try to convert the first PDF page to a PIL Image.
        Requires: pdf2image + poppler
        Returns PIL.Image or None if unavailable.
        """
        try:
            from pdf2image import convert_from_path
            pages = convert_from_path(self._pdf_path, dpi=120, first_page=1,
                                      last_page=1)
            return pages[0] if pages else None
        except Exception:
            return None

    def _show_image_preview(self, parent, pil_image):
        """Display the PIL image in a scrollable canvas."""
        try:
            from PIL import ImageTk
        except ImportError:
            self._show_text_preview(parent)
            return

        # Fit image to window width (~680px)
        max_w = 660
        w, h  = pil_image.size
        if w > max_w:
            ratio     = max_w / w
            pil_image = pil_image.resize((int(w*ratio), int(h*ratio)))

        tk_img = ImageTk.PhotoImage(pil_image)
        self._tk_img = tk_img   # keep reference

        canvas = tk.Canvas(parent, bg="white", highlightthickness=1,
                           highlightbackground="#cbd5e0")
        vsb    = ttk.Scrollbar(parent, orient="vertical",
                               command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        canvas.create_image(0, 0, anchor="nw", image=tk_img)
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(
                            int(-1*(e.delta/120)), "units"))

    def _show_text_preview(self, parent):
        """Fallback: show a formatted text summary of the certificate data."""
        v = self._data.get

        lines = [
            "=" * 60,
            "         SCHOOL LEAVING CERTIFICATE",
            "=" * 60,
            "",
            f"  LC Number        : {v('lc_number', '')}",
            f"  Student Name     : {v('full_name', '')}",
            f"  Father's Name    : {v('father_name', '')}",
            f"  Mother's Name    : {v('mother_name', '')}",
            f"  Date of Birth    : {v('dob', '')}",
            f"  DOB in Words     : {v('dob_words', '')}",
            f"  Nationality      : {v('nationality', 'INDIAN')}",
            f"  Religion         : {v('religion', '')}",
            f"  Caste            : {v('caste', '')}",
            f"  Sub Caste        : {v('sub_caste', '')}",
            f"  Place of Birth   : {v('place_of_birth', '')}",
            f"  District         : {v('district', '')}",
            f"  State            : {v('state', '')}",
            "",
            "-" * 60,
            f"  Admission Date   : {v('admission_date', '')}",
            f"  Last Class       : {v('last_class', '')}",
            f"  Leaving Date     : {v('leaving_date', '')}",
            f"  Progress         : {v('progress', '')}",
            f"  Gender           : {v('gender', '')}",
            f"  Last School      : {v('last_school', '')}",
            "",
            "-" * 60,
            f"  Reason for Leaving : {v('reason_leaving', '')}",
            f"  Remarks            : {v('remarks', '')}",
            "",
            "=" * 60,
            "  Class Teacher    Clerk    HM / Principal",
            "=" * 60,
        ]

        frame = tk.Frame(parent, bg="white", relief="solid", bd=1)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        txt = tk.Text(frame, font=("Courier", 9), bg="white", fg=FG_DARK,
                      relief="flat", wrap="none", state="normal")
        vsb = ttk.Scrollbar(frame, orient="vertical", command=txt.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=txt.xview)
        txt.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        txt.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        txt.insert("1.0", "\n".join(lines))
        txt.configure(state="disabled")

        # Info label
        info = tk.Label(parent,
                        text="ℹ  Install pdf2image + Pillow for a visual preview:  "
                             "pip install pdf2image Pillow",
                        font=("Helvetica", 8), fg="#718096", bg=BG, anchor="w")
        info.grid(row=1, column=0, sticky="ew", pady=(4, 0))

    # ── Buttons ───────────────────────────────────────────────────────────────

    def _build_buttons(self):
        bar = tk.Frame(self, bg="#e2e8f0")
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_columnconfigure((0, 1), weight=1)

        tk.Button(bar, text="⬇  Download / Save PDF",
                  command=self._download,
                  font=FHT, bg=BTN_DL, fg=FG_WHITE,
                  activebackground=BTN_DL, relief="flat",
                  cursor="hand2", padx=20, pady=10
                  ).grid(row=0, column=0, padx=10, pady=8, sticky="ew")

        tk.Button(bar, text="✖  Cancel",
                  command=self._cancel,
                  font=FHT, bg=BTN_CLOSE, fg=FG_WHITE,
                  activebackground=BTN_CLOSE, relief="flat",
                  cursor="hand2", padx=20, pady=10
                  ).grid(row=0, column=1, padx=10, pady=8, sticky="ew")

    def _download(self):
        """Save the PDF directly to the generated/ folder — no dialog needed."""
        import os
        from datetime import datetime
        from pdf_generator import GENERATED_DIR

        lc_num    = self._data.get("lc_number", "LC")
        safe_name = "".join(c for c in lc_num if c.isalnum() or c in "-_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename  = f"LC_{safe_name}_{timestamp}.pdf"

        os.makedirs(GENERATED_DIR, exist_ok=True)
        save_path = os.path.join(GENERATED_DIR, filename)

        try:
            shutil.copy2(self._pdf_path, save_path)
            messagebox.showinfo(
                "Saved",
                f"Certificate saved to:\n{save_path}",
                parent=self,
            )
            self.destroy()
        except Exception as exc:
            messagebox.showerror("Save Error", str(exc), parent=self)

    def _cancel(self):
        """Close without saving."""
        # Clean up temp file
        try:
            os.remove(self._pdf_path)
        except Exception:
            pass
        self.destroy()
