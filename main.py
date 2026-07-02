"""
main.py - Entry point for LCMS
Run: python main.py
"""

import tkinter as tk
from tkinter import ttk
import database as db
from ui.student_form import StudentForm
from ui.login_window import LoginWindow


def main():
    # ── Show login window first ───────────────────────────────────────────────
    login = LoginWindow()
    login.mainloop()

    if not login.is_authenticated():
        return   # user closed or cancelled — don't open the app

    # ── Authenticated — open main app ─────────────────────────────────────────
    db.initialize_db()

    root = tk.Tk()
    root.title("Leaving Certificate Management System")
    root.geometry("900x700")
    root.minsize(800, 600)
    root.configure(bg="#f5f5f5")

    root.grid_rowconfigure(0, weight=1)
    root.grid_columnconfigure(0, weight=1)

    root.update_idletasks()
    x = (root.winfo_screenwidth()  - 900) // 2
    y = (root.winfo_screenheight() - 700) // 2
    root.geometry(f"900x700+{x}+{y}")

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

    app = StudentForm(root)
    root.mainloop()


if __name__ == "__main__":
    main()
