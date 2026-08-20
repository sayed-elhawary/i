# styles.py
import tkinter as tk
from tkinter import ttk
from config import COLORS, FONT


def style_treeview():
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    for name, rowheight, fsize in [("Light.Treeview", 28, 11), ("Big.Treeview", 34, 12)]:
        style.configure(name, font=(FONT, fsize), rowheight=rowheight,
                        background="white", fieldbackground="white",
                        foreground=COLORS["text"], borderwidth=0)
        style.configure(f"{name}.Heading", font=(FONT, fsize, "bold"),
                        background="#E5EDFB", foreground="#1E3A8A",
                        padding=6, relief="flat")
        style.map(f"{name}.Heading", background=[("active", "#D6E3FA")])
        style.map(name, background=[("selected", COLORS["primary_soft"])],
                  foreground=[("selected", COLORS["text"])])

    style.configure("TScrollbar", background=COLORS["border"], troughcolor=COLORS["bg"],
                    borderwidth=0, arrowsize=12)