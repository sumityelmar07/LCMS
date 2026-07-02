"""
ui/login_window.py
Login window for LCMS — shown before the main app.
"""

import tkinter as tk
from tkinter import messagebox

# ── Credentials ───────────────────────────────────────────────────────────────
# Change PASSWORD to whatever you want
APP_USER     = "VIKAS MEKHALE"
PASSWORD     = "vikas123"   # ← change this password

# ── Colours ───────────────────────────────────────────────────────────────────
BG          = "#1a3c5e"
BG_CARD     = "#ffffff"
FG_WHITE    = "#ffffff"
FG_DARK     = "#1a202c"
FG_MID      = "#4a5568"
BTN_LOGIN   = "#276749"
BTN_EXIT    = "#718096"


class LoginWindow(tk.Tk):

    def __init__(self):
        super().__init__()
        self._authenticated = False

        self.title("LCMS — Login")
        self.resizable(False, False)
        self.configure(bg=BG)

        # Centre on screen
        self.update_idletasks()
        w, h = 420, 480
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

        self._build()
        self.bind("<Return>", lambda _: self._login())

    def _build(self):
        # ── Top banner ────────────────────────────────────────────────────────
        banner = tk.Frame(self, bg=BG, pady=30)
        banner.pack(fill="x")

        tk.Label(banner,
                 text="🏫",
                 font=("Helvetica", 36),
                 bg=BG, fg=FG_WHITE).pack()

        tk.Label(banner,
                 text="LCMS",
                 font=("Helvetica", 22, "bold"),
                 bg=BG, fg=FG_WHITE).pack()

        tk.Label(banner,
                 text="Leaving Certificate Management System",
                 font=("Helvetica", 9),
                 bg=BG, fg="#a0aec0").pack()

        # ── Card ──────────────────────────────────────────────────────────────
        card = tk.Frame(self, bg=BG_CARD, padx=36, pady=30,
                        relief="flat", bd=0)
        card.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        tk.Label(card,
                 text=f"Welcome, {APP_USER}",
                 font=("Helvetica", 13, "bold"),
                 fg=FG_DARK, bg=BG_CARD).pack(pady=(0, 4))

        tk.Label(card,
                 text="Enter your password to continue",
                 font=("Helvetica", 9),
                 fg=FG_MID, bg=BG_CARD).pack(pady=(0, 20))

        # Password field
        tk.Label(card, text="Password",
                 font=("Helvetica", 10, "bold"),
                 fg=FG_DARK, bg=BG_CARD,
                 anchor="w").pack(fill="x")

        self._pwd_var = tk.StringVar()
        pwd_frame = tk.Frame(card, bg="#e2e8f0", bd=1, relief="solid")
        pwd_frame.pack(fill="x", pady=(4, 16))

        self._pwd_entry = tk.Entry(
            pwd_frame,
            textvariable=self._pwd_var,
            font=("Helvetica", 11),
            show="●",
            relief="flat",
            bg="white",
            fg=FG_DARK,
            insertbackground=FG_DARK,
        )
        self._pwd_entry.pack(fill="x", ipady=8, padx=2, pady=2)
        self._pwd_entry.focus_set()

        # Show/hide password toggle
        self._show_pwd = tk.BooleanVar(value=False)
        tk.Checkbutton(card,
                       text="Show password",
                       variable=self._show_pwd,
                       command=self._toggle_show,
                       font=("Helvetica", 8),
                       fg=FG_MID, bg=BG_CARD,
                       activebackground=BG_CARD,
                       cursor="hand2").pack(anchor="w", pady=(0, 20))

        # Error label (hidden until wrong password)
        self._err_var = tk.StringVar()
        tk.Label(card, textvariable=self._err_var,
                 font=("Helvetica", 9),
                 fg="#c53030", bg=BG_CARD).pack(pady=(0, 8))

        # Login button
        tk.Button(card,
                  text="Login  →",
                  command=self._login,
                  font=("Helvetica", 11, "bold"),
                  bg=BTN_LOGIN, fg=FG_WHITE,
                  activebackground=BTN_LOGIN,
                  relief="flat", cursor="hand2",
                  pady=10).pack(fill="x", pady=(0, 8))

        # Exit button
        tk.Button(card,
                  text="Exit",
                  command=self.destroy,
                  font=("Helvetica", 10),
                  bg=BTN_EXIT, fg=FG_WHITE,
                  activebackground=BTN_EXIT,
                  relief="flat", cursor="hand2",
                  pady=8).pack(fill="x")

    def _toggle_show(self):
        self._pwd_entry.config(
            show="" if self._show_pwd.get() else "●"
        )

    def _login(self):
        entered = self._pwd_var.get()
        if entered == PASSWORD:
            self._authenticated = True
            self.destroy()
        else:
            self._err_var.set("❌  Incorrect password. Please try again.")
            self._pwd_var.set("")
            self._pwd_entry.focus_set()

    def is_authenticated(self) -> bool:
        return self._authenticated
