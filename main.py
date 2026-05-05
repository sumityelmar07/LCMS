"""
main.py - Entry point for LCMS
Run: python main.py
"""

import tkinter as tk
from tkinter import ttk
import database as db
from ui.student_form import StudentForm


def main():
    db.initialize_db()

    root = tk.Tk()
    root.title("Leaving Certificate Management System")
    root.geometry("900x700")
    root.minsize(800, 600)
    root.configure(bg="#f5f5f5")

    # ── CRITICAL: root grid must expand so StudentForm fills the window ───────
    root.grid_rowconfigure(0, weight=1)
    root.grid_columnconfigure(0, weight=1)

    # Centre on screen
    root.update_idletasks()
    x = (root.winfo_screenwidth()  - 900) // 2
    y = (root.winfo_screenheight() - 700) // 2
    root.geometry(f"900x700+{x}+{y}")

    # ttk styling
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TCombobox", font=("Helvetica", 10),
                    fieldbackground="white")
    style.configure("Treeview", rowheight=26, font=("Helvetica", 9),
                    background="white", fieldbackground="white")
    style.configure("Treeview.Heading",
                    font=("Helvetica", 9, "bold"), background="#e2e8f0")
    style.map("Treeview",
              background=[("selected", "#2b6cb0")],
              foreground=[("selected", "white")])
    style.configure("TScrollbar",
                    troughcolor="#f0f4f8", background="#cbd5e0")

    # StudentForm grids itself at (0,0) with sticky="nsew"
    app = StudentForm(root)
    # pack is NOT used — StudentForm.__init__ calls self.grid(...)

    root.mainloop()


if __name__ == "__main__":
    main()
