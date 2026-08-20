# widgets.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from config import COLORS, FONT, AUTOCOMPLETE_DELAY_MS
from database import search_items_multi, search_suppliers_multi


def darken(color_key):
    dark_map = {
        COLORS["primary"]: COLORS["primary_dark"],
        COLORS["success"]: COLORS["success_dark"],
        COLORS["danger"]: COLORS["danger_dark"],
        COLORS["warning"]: COLORS["warning_dark"],
        COLORS["purple"]: COLORS["purple_dark"],
        COLORS["teal"]: COLORS["teal_dark"],
        COLORS["cyan"]: COLORS["cyan_dark"],
        COLORS["gold"]: COLORS["gold_dark"],
        COLORS["gray"]: COLORS["gray_dark"],
    }
    return dark_map.get(color_key, color_key)


def frame(parent, bg=None, **kw):
    return tk.Frame(parent, bg=bg or COLORS["bg"], **kw)


def card(parent, **kw):
    f = tk.Frame(parent, bg=COLORS["card"], highlightbackground=COLORS["border"],
                 highlightthickness=1, bd=0, **kw)
    return f


def label(parent, text, size=12, bold=False, fg=None, bg=None, anchor="e", **kw):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                    fg=fg or COLORS["text"], bg=bg or COLORS["card"],
                    anchor=anchor, **kw)


def entry(parent, width=30, size=12, textvariable=None, show=None):
    e = tk.Entry(parent, width=width, font=(FONT, size), justify="right",
                 relief="solid", bd=1, highlightthickness=1,
                 highlightbackground=COLORS["border"], highlightcolor=COLORS["primary"],
                 bg="white", fg=COLORS["text"], insertbackground=COLORS["text"])
    if show:
        e.configure(show=show)
    if textvariable is not None:
        e.configure(textvariable=textvariable)
    return e


def button(parent, text, command, bg=None, fg="white", size=12, bold=True,
           padx=16, pady=8, width=None):
    bg = bg or COLORS["primary"]
    hoverbg = darken(bg)
    b = tk.Button(parent, text=text, command=command, font=(FONT, size, "bold" if bold else "normal"),
                  bg=bg, fg=fg, activebackground=hoverbg, activeforeground=fg,
                  relief="flat", bd=0, cursor="hand2", padx=padx, pady=pady)
    if width:
        b.configure(width=width)
    b.bind("<Enter>", lambda e: b.configure(bg=hoverbg))
    b.bind("<Leave>", lambda e: b.configure(bg=bg))
    return b


def hline(parent, color=None):
    tk.Frame(parent, height=1, bg=color or COLORS["border"]).pack(fill="x")


class ScrollFrame(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=COLORS["bg"], **kwargs)
        self.canvas = tk.Canvas(self, highlightthickness=0, bg=COLORS["bg"])
        v_scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=v_scroll.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

        self.inner = tk.Frame(self.canvas, bg=COLORS["bg"])
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))

    def _wheel(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120), "units")


def clear_tree(tree):
    for item in tree.get_children():
        tree.delete(item)


def enable_tree_copy(tree):
    def row_text(item_id):
        return "\t".join(str(v) for v in tree.item(item_id)["values"])

    def copy_selected(e=None):
        sel = tree.selection()
        if not sel:
            return "break"
        text = "\n".join(row_text(i) for i in sel)
        tree.clipboard_clear()
        tree.clipboard_append(text)
        return "break"

    menu = tk.Menu(tree, tearoff=0)
    menu.add_command(label="📋 نسخ", command=lambda: copy_selected())
    menu.add_command(label="📋 نسخ الكل", command=lambda: (
        tree.clipboard_clear(),
        tree.clipboard_append("\n".join(row_text(i) for i in tree.get_children()))
    ))

    tree.bind("<Control-c>", copy_selected)
    tree.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))


def build_tree(parent, columns, headings, widths, style="Light.Treeview", height=None):
    wrap = tk.Frame(parent, bg=COLORS["card"])
    tree = ttk.Treeview(wrap, columns=columns, show="headings", style=style,
                        height=height, displaycolumns=tuple(reversed(columns)))
    for col in columns:
        tree.heading(col, text=headings[col], anchor="e")
        tree.column(col, width=widths[col], anchor="e", minwidth=60)

    v_scroll = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=v_scroll.set)
    tree.pack(side="right", fill="both", expand=True)
    v_scroll.pack(side="left", fill="y")

    tree.tag_configure("odd", background=COLORS["row_alt"])
    tree.tag_configure("even", background="white")
    enable_tree_copy(tree)
    return wrap, tree


def create_header(parent, title, back_command, subtitle=None, accent=None):
    accent = accent or COLORS["primary"]
    wrap = tk.Frame(parent, bg="white")
    wrap.pack(fill="x")

    tk.Frame(wrap, height=4, bg=accent).pack(fill="x")

    header = tk.Frame(wrap, bg="white", height=58)
    header.pack(fill="x")
    header.pack_propagate(False)

    title_box = tk.Frame(header, bg="white")
    title_box.pack(side="right", padx=20)
    label(title_box, title, size=18, bold=True, bg="white").pack(anchor="e", pady=(10, 0))
    if subtitle:
        label(title_box, subtitle, size=10, fg=COLORS["text_muted"], bg="white").pack(anchor="e")

    button(header, "⟵ رجوع", back_command, bg=COLORS["gray"], size=11,
           padx=14, pady=6).pack(side="left", padx=16)

    hline(wrap)


def section_card(parent, title, icon="", number=None, accent=None):
    accent = accent or COLORS["primary"]
    c = card(parent)
    c.pack(fill="x", pady=(0, 10))

    hdr = tk.Frame(c, bg=COLORS["card"])
    hdr.pack(fill="x", padx=16, pady=(10, 4))

    row = tk.Frame(hdr, bg=COLORS["card"])
    row.pack(side="right")

    if number is not None:
        badge = tk.Label(row, text=str(number), width=2, bg=accent, fg="white",
                         font=(FONT, 11, "bold"))
        badge.pack(side="right", padx=(6, 0))

    label(row, f"{icon} {title}".strip(), size=14, bold=True, bg=COLORS["card"]).pack(side="right")
    hline(c)

    body = tk.Frame(c, bg=COLORS["card"])
    body.pack(fill="x", padx=16, pady=(10, 14))
    return c, body


def stat_tile(parent, title, icon="", color=None):
    color = color or COLORS["primary"]
    box = tk.Frame(parent, bg=COLORS["row_alt"], highlightbackground=COLORS["border"],
                   highlightthickness=1)
    box.pack(side="right", expand=True, fill="both", padx=4, pady=2)

    label(box, f"{icon} {title}".strip(), size=10, bold=True, fg=COLORS["text_muted"],
          bg=COLORS["row_alt"], anchor="center").pack(pady=(8, 2), fill="x")
    val = label(box, "—", size=15, bold=True, fg=color, bg=COLORS["row_alt"],
                anchor="center")
    val.pack(pady=(0, 8), fill="x")
    return val


class Modal(tk.Toplevel):
    def __init__(self, parent, title, width=460, height=480):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=COLORS["bg"])
        self.transient(parent)
        self.grab_set()
        self.resizable(False, False)

        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.main = tk.Frame(self, bg="white")
        self.main.pack(fill="both", expand=True, padx=8, pady=8)

        label(self.main, title, size=16, bold=True, bg="white").pack(anchor="e", padx=14, pady=(12, 6))
        hline(self.main)

        self.fields_frame = tk.Frame(self.main, bg="white")
        self.fields_frame.pack(fill="both", expand=True, padx=14, pady=6)
        self.focus_force()

    def add_field(self, label_text, required=False):
        f = tk.Frame(self.fields_frame, bg="white")
        f.pack(fill="x", pady=5)
        label(f, label_text + (" *" if required else ""), size=11, bold=True,
              fg=COLORS["text_soft"], bg="white").pack(anchor="e", pady=(0, 3))
        e = entry(f, width=40)
        e.pack(anchor="e", fill="x", ipady=4)
        return e

    def add_button(self, text, command, color=None, hover=None):
        button(self.main, text, command, bg=color or COLORS["primary"],
               size=12).pack(anchor="e", padx=14, pady=(10, 12))


class AutocompleteEntry(tk.Frame):
    def __init__(self, parent, fetch_func, on_select, placeholder="ابحث...",
                 width=46, format_func=None):
        super().__init__(parent, bg=COLORS["card"])
        self.fetch_func = fetch_func
        self.on_select_callback = on_select
        self.format_func = format_func or (lambda r: f"{r[1]} — {r[0]}")
        self.results = []
        self._suppress = False
        self._job = None
        self.placeholder = placeholder

        self.var = tk.StringVar()
        self.entry = entry(self, width=width, size=13, textvariable=self.var)
        self.entry.pack(fill="x", ipady=4)
        self._show_placeholder()

        self.var.trace_add("write", self._on_change)
        self.entry.bind("<Down>", self._focus_list)
        self.entry.bind("<Escape>", lambda e: self._close())
        self.entry.bind("<Return>", self._pick_first)
        self.entry.bind("<FocusIn>", self._clear_placeholder)
        self.entry.bind("<FocusOut>", self._delayed_close)

        self.dropdown = None
        self.listbox = None
        self._has_placeholder = True

    def _show_placeholder(self):
        self._suppress = True
        self.var.set(self.placeholder)
        self.entry.configure(fg=COLORS["text_muted"])
        self._suppress = False
        self._has_placeholder = True

    def _clear_placeholder(self, e=None):
        if self._has_placeholder:
            self._suppress = True
            self.var.set("")
            self.entry.configure(fg=COLORS["text"])
            self._suppress = False
            self._has_placeholder = False

    def _on_change(self, *_):
        if self._suppress:
            return
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
        text = self.var.get().strip()
        if not text:
            self._close()
            return
        self._job = self.after(AUTOCOMPLETE_DELAY_MS, lambda: self._run_search(text))

    def _run_search(self, text):
        self._job = None
        if self._suppress or not text:
            return
        try:
            self.results = self.fetch_func(text)[:8]
        except Exception:
            self.results = []
        self._show_dropdown()

    def _show_dropdown(self):
        if self.dropdown is None:
            self.dropdown = tk.Toplevel(self)
            self.dropdown.overrideredirect(True)
            try:
                self.dropdown.attributes("-topmost", True)
            except Exception:
                pass
            outer = tk.Frame(self.dropdown, bg=COLORS["border"], bd=0)
            outer.pack(fill="both", expand=True)
            self.listbox = tk.Listbox(
                outer, font=(FONT, 12), activestyle="none",
                selectbackground=COLORS["primary"], selectforeground="white",
                bg="white", fg=COLORS["text"], relief="flat", bd=0,
                justify="right", highlightthickness=0
            )
            self.listbox.pack(fill="both", expand=True, padx=1, pady=1)
            self.listbox.bind("<<ListboxSelect>>", self._pick)
            self.listbox.bind("<Return>", self._pick)
            self.listbox.bind("<Escape>", lambda e: self._close())

        self.listbox.delete(0, "end")
        if not self.results:
            self.listbox.insert("end", "لا توجد نتائج")
            self.listbox.itemconfig(0, fg=COLORS["text_muted"])
        else:
            for row in self.results:
                self.listbox.insert("end", "  " + self.format_func(row))

        try:
            x = self.entry.winfo_rootx()
            y = self.entry.winfo_rooty() + self.entry.winfo_height() + 2
            w = max(self.entry.winfo_width(), 260)
            h = min(200, 28 * max(len(self.results), 1) + 6)
            self.dropdown.geometry(f"{w}x{h}+{x}+{y}")
            self.dropdown.deiconify()
        except Exception:
            pass

    def _focus_list(self, e):
        if self.dropdown and self.results:
            self.listbox.focus_set()
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(0)
        return "break"

    def _pick_first(self, e=None):
        if self.dropdown and self.results:
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(0)
            self._pick()

    def _pick(self, e=None):
        if not self.results:
            return
        sel = self.listbox.curselection()
        if not sel:
            return
        row = self.results[sel[0]]
        self._suppress = True
        self.var.set(row[1])
        self.entry.configure(fg=COLORS["text"])
        self._has_placeholder = False
        self._suppress = False
        self._close()
        self.on_select_callback(row)

    def _delayed_close(self, e=None):
        self.after(150, self._maybe_close)

    def _maybe_close(self):
        try:
            focused = self.focus_get()
        except Exception:
            focused = None
        if focused not in (self.entry, self.listbox):
            self._close()
        if not self.var.get().strip():
            self._show_placeholder()

    def _close(self):
        if self.dropdown:
            try:
                self.dropdown.destroy()
            except Exception:
                pass
            self.dropdown = None
            self.listbox = None

    def get(self):
        return "" if self._has_placeholder else self.var.get()

    def set_text(self, text):
        self._suppress = True
        self.var.set(text)
        self.entry.configure(fg=COLORS["text"])
        self._has_placeholder = False
        self._suppress = False
        self._close()

    def clear(self):
        self._show_placeholder()
        self._close()


class FilterMixin:
    def setup_filter(self, container, accent=None):
        accent = accent or COLORS["primary"]

        c = card(container)
        c.pack(fill="x", pady=(0, 10))

        inner = tk.Frame(c, bg=COLORS["card"])
        inner.pack(fill="x", padx=16, pady=10)

        label(inner, "🗓 فلتر التاريخ", size=12, bold=True, bg=COLORS["card"]).pack(side="right", padx=(0, 10))

        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")

        for lbl, attr, default in [("من:", "from_date", yesterday), ("إلى:", "to_date", today)]:
            label(inner, lbl, size=11, fg=COLORS["text_muted"], bg=COLORS["card"]).pack(side="right", padx=(0, 4))
            e = entry(inner, width=12, size=10)
            e.pack(side="right", padx=(0, 10), ipady=3)
            e.insert(0, default)
            setattr(self, attr, e)

        button(inner, "تطبيق", self.apply_filter, bg=accent, size=10, padx=10, pady=4).pack(side="right", padx=4)
        button(inner, "مسح", self.clear_filter, bg=COLORS["gray"], size=10, padx=10, pady=4).pack(side="right", padx=4)

    def get_filter_dates(self):
        from_d = self.from_date.get().strip()
        to_d = self.to_date.get().strip()

        try:
            if from_d:
                datetime.strptime(from_d, "%Y-%m-%d")
            if to_d:
                datetime.strptime(to_d, "%Y-%m-%d")
            if from_d and to_d and from_d > to_d:
                messagebox.showerror("خطأ", "تاريخ البداية لا يمكن أن يكون بعد تاريخ النهاية")
                return None, None
            return from_d, to_d
        except ValueError:
            messagebox.showerror("خطأ", "التاريخ غير صحيح. استخدم YYYY-MM-DD")
            return None, None