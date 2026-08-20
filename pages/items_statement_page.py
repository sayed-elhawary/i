# pages/items_statement_page.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

from config import COLORS, FONT
from widgets import create_header
from database import db_connect


class ItemsStatementPage(tk.Frame):
    """
    كشف الأصناف - واجهة عربية RTL احترافية.

    مهم:
    الجدول مصمم ليظهر بصرياً من اليسار إلى اليمين:
    الكود | الصنف | الوحدة | الكمية | السعر | الإجمالي | تاريخ الإضافة

    لذلك ترتيب Treeview الداخلي هنا معكوس عمداً، لأن واجهة التطبيق عربية
    ونريد أن يظهر الكود في أقصى الشمال بصرياً.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller

        self._setup_style()
        self._build_page()
        self.load_items()

    # =========================================================
    # Helpers
    # =========================================================

    def _color(self, key, default):
        return COLORS.get(key, default)

    def _rtl_pack(self, widget, **kwargs):
        """مساعد بسيط لترتيب عناصر الواجهة العربية."""
        return widget.pack(**kwargs)

    # =========================================================
    # Professional styles
    # =========================================================

    def _setup_style(self):
        style = ttk.Style(self)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Items.Treeview",
            background="#FFFFFF",
            foreground="#172033",
            fieldbackground="#FFFFFF",
            rowheight=42,
            font=(FONT, 10),
            borderwidth=0,
            relief="flat",
        )

        style.map(
            "Items.Treeview",
            background=[
                ("selected", self._color("primary", "#2563EB"))
            ],
            foreground=[
                ("selected", "#FFFFFF")
            ],
        )

        style.configure(
            "Items.Treeview.Heading",
            background="#F1F5F9",
            foreground="#172033",
            font=(FONT, 10, "bold"),
            borderwidth=0,
            relief="flat",
            padding=(12, 12),
        )

        style.map(
            "Items.Treeview.Heading",
            background=[
                ("active", "#E2E8F0")
            ]
        )

        style.configure(
            "Items.Vertical.TScrollbar",
            background="#CBD5E1",
            troughcolor="#F8FAFC",
            borderwidth=0,
            arrowsize=12,
        )

        style.configure(
            "Items.Horizontal.TScrollbar",
            background="#CBD5E1",
            troughcolor="#F8FAFC",
            borderwidth=0,
            arrowsize=12,
        )

    # =========================================================
    # Main page
    # =========================================================

    def _build_page(self):
        # -----------------------------------------------------
        # Header
        # -----------------------------------------------------
        create_header(
            self,
            "📋 كشف الأصناف",
            self.controller.show_dashboard
        )

        content = tk.Frame(
            self,
            bg=COLORS["bg"]
        )
        content.pack(
            expand=True,
            fill="both",
            padx=24,
            pady=(14, 18)
        )

        # -----------------------------------------------------
        # Page title - RTL
        # -----------------------------------------------------
        title_section = tk.Frame(
            content,
            bg=COLORS["bg"]
        )
        title_section.pack(
            fill="x",
            pady=(0, 15)
        )

        title_right = tk.Frame(
            title_section,
            bg=COLORS["bg"]
        )
        title_right.pack(
            side="right",
            anchor="e"
        )

        tk.Label(
            title_right,
            text="كشف الأصناف",
            font=(FONT, 21, "bold"),
            bg=COLORS["bg"],
            fg=self._color("text", "#172033"),
            anchor="e",
            justify="right",
        ).pack(anchor="e")

        tk.Label(
            title_right,
            text="عرض ومراجعة الأصناف والكميات والأسعار وقيمة المخزون",
            font=(FONT, 10),
            bg=COLORS["bg"],
            fg=self._color("text_muted", "#64748B"),
            anchor="e",
            justify="right",
        ).pack(
            anchor="e",
            pady=(4, 0)
        )

        # -----------------------------------------------------
        # Toolbar - RTL
        # -----------------------------------------------------
        toolbar = tk.Frame(
            content,
            bg="#FFFFFF",
            highlightbackground="#DCE3EC",
            highlightthickness=1,
        )
        toolbar.pack(
            fill="x",
            pady=(0, 14)
        )

        toolbar_inner = tk.Frame(
            toolbar,
            bg="#FFFFFF"
        )
        toolbar_inner.pack(
            fill="x",
            padx=14,
            pady=12
        )

        # الأزرار ناحية اليمين
        buttons = tk.Frame(
            toolbar_inner,
            bg="#FFFFFF"
        )
        buttons.pack(
            side="right",
            anchor="e"
        )

        self._make_button(
            buttons,
            "🔄 تحديث",
            self.load_items,
            self._color("primary", "#2563EB")
        ).pack(
            side="right",
            padx=(0, 6)
        )

        self._make_button(
            buttons,
            "📊 الإجماليات",
            self.show_totals,
            self._color("success", "#16A34A")
        ).pack(
            side="right",
            padx=6
        )

        self._make_button(
            buttons,
            "📥 تصدير",
            self.export_data,
            self._color("warning", "#D97706")
        ).pack(
            side="right",
            padx=6
        )

        # البحث ناحية اليسار
        search_box = tk.Frame(
            toolbar_inner,
            bg="#FFFFFF"
        )
        search_box.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(15, 0)
        )

        search_label = tk.Label(
            search_box,
            text="بحث في الأصناف",
            font=(FONT, 10, "bold"),
            bg="#FFFFFF",
            fg="#334155",
        )
        search_label.pack(
            side="right",
            padx=(0, 9)
        )

        self.search_var = tk.StringVar()

        search_container = tk.Frame(
            search_box,
            bg="#F8FAFC",
            highlightbackground="#CBD5E1",
            highlightthickness=1,
        )
        search_container.pack(
            side="right",
            fill="x",
            expand=True
        )

        tk.Label(
            search_container,
            text="🔎",
            font=(FONT, 12),
            bg="#F8FAFC",
            fg=self._color("primary", "#2563EB"),
        ).pack(
            side="right",
            padx=(8, 4)
        )

        self.search_entry = tk.Entry(
            search_container,
            textvariable=self.search_var,
            font=(FONT, 10),
            bg="#F8FAFC",
            fg="#172033",
            insertbackground="#172033",
            relief="flat",
            bd=0,
            justify="right",
        )
        self.search_entry.pack(
            side="right",
            fill="x",
            expand=True,
            padx=(5, 10),
            ipady=8,
        )

        self.search_entry.bind(
            "<KeyRelease>",
            self._on_search
        )
        self.search_entry.bind(
            "<Return>",
            lambda e: self.search_items()
        )
        self.search_entry.bind(
            "<Escape>",
            self._clear_search
        )

        # -----------------------------------------------------
        # Statistics cards
        # -----------------------------------------------------
        stats_cards = tk.Frame(
            content,
            bg=COLORS["bg"]
        )
        stats_cards.pack(
            fill="x",
            pady=(0, 14)
        )

        self.card_items = self._create_stat_card(
            stats_cards,
            "📦",
            "عدد الأصناف",
            "0",
            self._color("primary", "#2563EB")
        )

        self.card_quantity = self._create_stat_card(
            stats_cards,
            "📊",
            "إجمالي الكميات",
            "0.00",
            self._color("success", "#16A34A")
        )

        self.card_value = self._create_stat_card(
            stats_cards,
            "💰",
            "إجمالي قيمة المخزون",
            "0.00 جنيه",
            self._color("warning", "#D97706")
        )

        # ترتيب البطاقات من اليمين لليسار
        self.card_value.pack(
            side="right",
            fill="x",
            expand=True,
            padx=(6, 0)
        )

        self.card_quantity.pack(
            side="right",
            fill="x",
            expand=True,
            padx=6
        )

        self.card_items.pack(
            side="right",
            fill="x",
            expand=True,
            padx=(0, 6)
        )

        # -----------------------------------------------------
        # Table card
        # -----------------------------------------------------
        table_card = tk.Frame(
            content,
            bg="#FFFFFF",
            highlightbackground="#D8E0E9",
            highlightthickness=1,
        )
        table_card.pack(
            expand=True,
            fill="both"
        )

        # Table header
        table_header = tk.Frame(
            table_card,
            bg="#FFFFFF"
        )
        table_header.pack(
            fill="x",
            padx=16,
            pady=(12, 7)
        )

        tk.Label(
            table_header,
            text="بيانات الأصناف",
            font=(FONT, 11, "bold"),
            bg="#FFFFFF",
            fg="#172033",
        ).pack(
            side="right"
        )

        self.result_label = tk.Label(
            table_header,
            text="0 نتيجة",
            font=(FONT, 9),
            bg="#FFFFFF",
            fg="#64748B",
        )
        self.result_label.pack(
            side="left"
        )

        # -----------------------------------------------------
        # Treeview
        #
        # لأن الواجهة RTL ونريد بصرياً:
        # الكود | الصنف | الوحدة | الكمية | السعر | الإجمالي | التاريخ
        #
        # نضع الأعمدة داخلياً بالعكس:
        # التاريخ | الإجمالي | السعر | الكمية | الوحدة | الصنف | الكود
        # -----------------------------------------------------
        table_area = tk.Frame(
            table_card,
            bg="#FFFFFF"
        )
        table_area.pack(
            expand=True,
            fill="both",
            padx=10,
            pady=(0, 10)
        )

        columns = (
            "created_at",
            "total",
            "price",
            "quantity",
            "unit",
            "name",
            "code",
        )

        self.tree = ttk.Treeview(
            table_area,
            columns=columns,
            show="headings",
            style="Items.Treeview",
            selectmode="extended",
        )

        headings = {
            "created_at": "تاريخ الإضافة",
            "total": "الإجمالي",
            "price": "السعر",
            "quantity": "الكمية",
            "unit": "الوحدة",
            "name": "الصنف",
            "code": "الكود",
        }

        widths = {
            "created_at": 145,
            "total": 135,
            "price": 115,
            "quantity": 115,
            "unit": 95,
            "name": 280,
            "code": 125,
        }

        anchors = {
            "created_at": "center",
            "total": "e",
            "price": "e",
            "quantity": "e",
            "unit": "center",
            "name": "e",
            "code": "center",
        }

        for column in columns:
            self.tree.heading(
                column,
                text=headings[column],
                anchor="center",
            )

            self.tree.column(
                column,
                width=widths[column],
                minwidth=70,
                anchor=anchors[column],
                stretch=True,
            )

        v_scroll = ttk.Scrollbar(
            table_area,
            orient="vertical",
            command=self.tree.yview,
            style="Items.Vertical.TScrollbar",
        )

        h_scroll = ttk.Scrollbar(
            table_area,
            orient="horizontal",
            command=self.tree.xview,
            style="Items.Horizontal.TScrollbar",
        )

        self.tree.configure(
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
        )

        # مهم:
        # مكان الـ Treeview في RTL يكون بحيث لا نعكس ترتيب الأعمدة مرة أخرى.
        self.tree.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        v_scroll.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        h_scroll.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        table_area.grid_rowconfigure(
            0,
            weight=1
        )
        table_area.grid_columnconfigure(
            0,
            weight=1
        )

        # صفوف متبادلة
        self.tree.tag_configure(
            "even",
            background="#FFFFFF"
        )
        self.tree.tag_configure(
            "odd",
            background="#F8FAFC"
        )

        self.tree.tag_configure(
            "negative",
            foreground="#DC2626"
        )

        # أحداث الجدول
        self.tree.bind(
            "<Control-c>",
            self.copy_selected
        )

        self.tree.bind(
            "<Button-3>",
            self._show_context_menu
        )

        self.tree.bind(
            "<Double-1>",
            self._copy_row
        )

        # -----------------------------------------------------
        # Bottom status
        # -----------------------------------------------------
        bottom = tk.Frame(
            content,
            bg=COLORS["bg"]
        )
        bottom.pack(
            fill="x",
            pady=(9, 0)
        )

        self.stats_label = tk.Label(
            bottom,
            text="",
            font=(FONT, 9),
            bg=COLORS["bg"],
            fg="#64748B",
            anchor="e",
            justify="right",
        )
        self.stats_label.pack(
            side="right"
        )

        tk.Label(
            bottom,
            text="F5 تحديث   •   Ctrl+C نسخ   •   Esc مسح البحث",
            font=(FONT, 8),
            bg=COLORS["bg"],
            fg="#94A3B8",
        ).pack(
            side="left"
        )

        # -----------------------------------------------------
        # Context menu
        # -----------------------------------------------------
        self.context_menu = tk.Menu(
            self,
            tearoff=False,
            font=(FONT, 10),
        )

        self.context_menu.add_command(
            label="📋 نسخ المحدد",
            command=self.copy_selected
        )

        self.context_menu.add_command(
            label="🔄 تحديث البيانات",
            command=self.load_items
        )

        self.context_menu.add_separator()

        self.context_menu.add_command(
            label="🧹 مسح البحث",
            command=self._clear_search
        )

        # Shortcuts
        self.bind_all(
            "<F5>",
            lambda e: self.load_items()
        )

        self.bind_all(
            "<Control-c>",
            self.copy_selected
        )

    # =========================================================
    # UI components
    # =========================================================

    def _make_button(self, parent, text, command, color):
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=(FONT, 9, "bold"),
            bg=color,
            fg="white",
            activebackground=color,
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=15,
            pady=8,
        )

    def _create_stat_card(
        self,
        parent,
        icon,
        title,
        value,
        accent
    ):
        card = tk.Frame(
            parent,
            bg="#FFFFFF",
            highlightbackground="#DCE3EC",
            highlightthickness=1,
        )

        inner = tk.Frame(
            card,
            bg="#FFFFFF"
        )
        inner.pack(
            fill="both",
            padx=13,
            pady=10
        )

        icon_label = tk.Label(
            inner,
            text=icon,
            font=(FONT, 16),
            bg="#FFFFFF",
            fg=accent,
        )
        icon_label.pack(
            side="right",
            padx=(0, 10)
        )

        text_frame = tk.Frame(
            inner,
            bg="#FFFFFF"
        )
        text_frame.pack(
            side="right",
            fill="x",
            expand=True
        )

        tk.Label(
            text_frame,
            text=title,
            font=(FONT, 8),
            bg="#FFFFFF",
            fg="#64748B",
            anchor="e",
            justify="right",
        ).pack(
            anchor="e"
        )

        value_label = tk.Label(
            text_frame,
            text=value,
            font=(FONT, 12, "bold"),
            bg="#FFFFFF",
            fg="#172033",
            anchor="e",
            justify="right",
        )
        value_label.pack(
            anchor="e",
            pady=(2, 0)
        )

        card.value_label = value_label
        return card

    # =========================================================
    # Search
    # =========================================================

    def _on_search(self, event=None):
        self.search_items()

    def _clear_search(self, event=None):
        self.search_var.set("")
        self.load_items()
        self.search_entry.focus_set()
        return "break"

    def search_items(self):
        search_text = self.search_var.get().strip()

        if not search_text:
            self.load_items()
            return

        conn = None

        try:
            conn = db_connect()
            cur = conn.cursor()

            cur.execute(
                """
                SELECT code, name, unit, balance, price, created_at
                FROM items
                WHERE code LIKE ? OR name LIKE ?
                ORDER BY name COLLATE NOCASE
                """,
                (
                    f"%{search_text}%",
                    f"%{search_text}%"
                )
            )

            rows = cur.fetchall()
            self.update_tree(rows)

        except Exception as exc:
            messagebox.showerror(
                "خطأ في البحث",
                f"حدث خطأ أثناء البحث:\n{exc}",
                parent=self,
            )

        finally:
            if conn:
                conn.close()

    # =========================================================
    # Database
    # =========================================================

    def load_items(self):
        conn = None

        try:
            conn = db_connect()
            cur = conn.cursor()

            cur.execute(
                """
                SELECT code, name, unit, balance, price, created_at
                FROM items
                ORDER BY name COLLATE NOCASE
                """
            )

            rows = cur.fetchall()
            self.update_tree(rows)

        except Exception as exc:
            messagebox.showerror(
                "خطأ",
                f"تعذر تحميل الأصناف:\n{exc}",
                parent=self,
            )

        finally:
            if conn:
                conn.close()

    # =========================================================
    # Table
    # =========================================================

    def update_tree(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)

        total_quantity = 0.0
        total_value = 0.0

        for index, row in enumerate(rows):
            code, name, unit, balance, price, created_at = row

            try:
                balance_num = float(balance or 0)
            except (TypeError, ValueError):
                balance_num = 0.0

            try:
                price_num = float(price or 0)
            except (TypeError, ValueError):
                price_num = 0.0

            total = balance_num * price_num

            created_at_display = (
                str(created_at)[:10]
                if created_at
                else "-"
            )

            balance_str = f"{balance_num:,.2f}"
            price_str = f"{price_num:,.2f}"
            total_str = f"{total:,.2f}"

            tag = "even" if index % 2 == 0 else "odd"

            # بصرياً في الجدول العربي:
            #
            # الشمال
            # الكود | الصنف | الوحدة | الكمية | السعر | الإجمالي | التاريخ
            #                                        اليمين
            #
            # لذلك قيم Treeview الداخلية معكوسة.
            self.tree.insert(
                "",
                "end",
                values=(
                    created_at_display,
                    total_str,
                    price_str,
                    balance_str,
                    unit if unit is not None else "",
                    name if name is not None else "",
                    code if code is not None else "",
                ),
                tags=(tag,),
            )

            total_quantity += balance_num
            total_value += total

        count = len(rows)

        self.card_items.value_label.config(
            text=f"{count:,}"
        )

        self.card_quantity.value_label.config(
            text=f"{total_quantity:,.2f}"
        )

        self.card_value.value_label.config(
            text=f"{total_value:,.2f} جنيه"
        )

        self.result_label.config(
            text=f"{count:,} نتيجة"
        )

        self.stats_label.config(
            text=(
                f"📦 إجمالي الأصناف: {count:,}"
                f"    |    📊 إجمالي الكميات: {total_quantity:,.2f}"
                f"    |    💰 إجمالي القيمة: {total_value:,.2f} جنيه"
            )
        )

    # =========================================================
    # Totals window
    # =========================================================

    def show_totals(self):
        total_window = tk.Toplevel(self)
        total_window.title("📊 إجماليات الأصناف")
        total_window.geometry("620x450")
        total_window.minsize(540, 400)
        total_window.configure(
            bg=COLORS["bg"]
        )
        total_window.transient(self)
        total_window.grab_set()

        self._center_window(total_window)

        container = tk.Frame(
            total_window,
            bg=COLORS["bg"]
        )
        container.pack(
            expand=True,
            fill="both",
            padx=30,
            pady=28
        )

        title = tk.Label(
            container,
            text="📊 إجماليات الأصناف",
            font=(FONT, 19, "bold"),
            bg=COLORS["bg"],
            fg=self._color("primary", "#2563EB"),
            anchor="e",
            justify="right",
        )
        title.pack(
            anchor="e"
        )

        tk.Label(
            container,
            text="ملخص كامل لقيمة وكميات المخزون الحالية",
            font=(FONT, 10),
            bg=COLORS["bg"],
            fg="#64748B",
            anchor="e",
            justify="right",
        ).pack(
            anchor="e",
            pady=(4, 18)
        )

        conn = None

        try:
            conn = db_connect()
            cur = conn.cursor()

            cur.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(SUM(balance), 0),
                    COALESCE(SUM(balance * price), 0)
                FROM items
                """
            )

            data = cur.fetchone()

        except Exception as exc:
            messagebox.showerror(
                "خطأ",
                f"تعذر حساب الإجماليات:\n{exc}",
                parent=total_window
            )
            total_window.destroy()
            return

        finally:
            if conn:
                conn.close()

        count, total_qty, total_value = (
            data or (0, 0, 0)
        )

        try:
            total_qty = float(total_qty or 0)
        except (TypeError, ValueError):
            total_qty = 0.0

        try:
            total_value = float(total_value or 0)
        except (TypeError, ValueError):
            total_value = 0.0

        average_price = (
            total_value / total_qty
            if total_qty
            else 0
        )

        cards = tk.Frame(
            container,
            bg=COLORS["bg"]
        )
        cards.pack(
            fill="both",
            expand=True
        )

        self._summary_card(
            cards,
            "📦",
            "عدد الأصناف الكلي",
            f"{count:,} صنف",
            0,
            0
        )

        self._summary_card(
            cards,
            "📊",
            "إجمالي الكميات",
            f"{total_qty:,.2f} وحدة",
            0,
            1
        )

        self._summary_card(
            cards,
            "💰",
            "إجمالي القيمة",
            f"{total_value:,.2f} جنيه",
            1,
            0
        )

        self._summary_card(
            cards,
            "📈",
            "متوسط السعر",
            f"{average_price:,.2f} جنيه",
            1,
            1
        )

        cards.grid_columnconfigure(
            0,
            weight=1
        )
        cards.grid_columnconfigure(
            1,
            weight=1
        )
        cards.grid_rowconfigure(
            0,
            weight=1
        )
        cards.grid_rowconfigure(
            1,
            weight=1
        )

        tk.Button(
            container,
            text="إغلاق",
            command=total_window.destroy,
            font=(FONT, 10, "bold"),
            bg=self._color("danger", "#DC2626"),
            fg="white",
            activebackground=self._color(
                "danger",
                "#DC2626"
            ),
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=28,
            pady=9
        ).pack(
            anchor="e",
            pady=(16, 0)
        )

    def _summary_card(
        self,
        parent,
        icon,
        title,
        value,
        row,
        column
    ):
        card = tk.Frame(
            parent,
            bg="#FFFFFF",
            highlightbackground="#DCE3EC",
            highlightthickness=1,
        )

        card.grid(
            row=row,
            column=column,
            sticky="nsew",
            padx=5,
            pady=5
        )

        tk.Label(
            card,
            text=icon,
            font=(FONT, 18),
            bg="#FFFFFF",
            fg=self._color("primary", "#2563EB")
        ).pack(
            anchor="e",
            padx=15,
            pady=(13, 2)
        )

        tk.Label(
            card,
            text=title,
            font=(FONT, 9),
            bg="#FFFFFF",
            fg="#64748B",
            anchor="e",
            justify="right"
        ).pack(
            anchor="e",
            padx=15
        )

        tk.Label(
            card,
            text=value,
            font=(FONT, 13, "bold"),
            bg="#FFFFFF",
            fg="#172033",
            anchor="e",
            justify="right"
        ).pack(
            anchor="e",
            padx=15,
            pady=(4, 13)
        )

    def _center_window(self, window):
        window.update_idletasks()

        width = window.winfo_width()
        height = window.winfo_height()

        x = (
            window.winfo_screenwidth() // 2
            - width // 2
        )

        y = (
            window.winfo_screenheight() // 2
            - height // 2
        )

        window.geometry(
            f"{width}x{height}+{x}+{y}"
        )

    # =========================================================
    # Export
    # =========================================================

    def export_data(self):
        file_path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[
                ("CSV files", "*.csv"),
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ],
            title="حفظ تقرير الأصناف"
        )

        if not file_path:
            return

        try:
            if file_path.lower().endswith(".csv"):
                self.export_csv(file_path)
            else:
                self.export_txt(file_path)

            messagebox.showinfo(
                "تم بنجاح",
                f"✅ تم تصدير التقرير بنجاح إلى:\n{file_path}",
                parent=self
            )

        except Exception as exc:
            messagebox.showerror(
                "خطأ في التصدير",
                f"حدث خطأ أثناء التصدير:\n{exc}",
                parent=self
            )

    def export_txt(self, file_path):
        with open(
            file_path,
            "w",
            encoding="utf-8"
        ) as f:
            f.write("=" * 120 + "\n")
            f.write("كشف الأصناف\n")
            f.write(
                "التاريخ: "
                + datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
                + "\n"
            )
            f.write("=" * 120 + "\n\n")

            # نفس الشكل البصري المطلوب:
            # الكود | الصنف | الوحدة | الكمية | السعر | الإجمالي | التاريخ
            f.write(
                f"{'الكود':<18}"
                f"{'الصنف':<30}"
                f"{'الوحدة':<12}"
                f"{'الكمية':<16}"
                f"{'السعر':<16}"
                f"{'الإجمالي':<18}"
                f"{'التاريخ':<14}\n"
            )

            f.write("-" * 120 + "\n")

            total_qty = 0.0
            total_value = 0.0

            for item in self.tree.get_children():
                values = self.tree.item(
                    item
                )["values"]

                # داخلياً:
                # [تاريخ, إجمالي, سعر, كمية, وحدة, صنف, كود]
                date = str(values[0])
                total = str(values[1])
                price = str(values[2])
                quantity = str(values[3])
                unit = str(values[4])
                name = str(values[5])
                code = str(values[6])

                f.write(
                    f"{code:<18}"
                    f"{name:<30}"
                    f"{unit:<12}"
                    f"{quantity:<16}"
                    f"{price:<16}"
                    f"{total:<18}"
                    f"{date:<14}\n"
                )

                try:
                    total_qty += float(
                        quantity.replace(",", "")
                    )
                except ValueError:
                    pass

                try:
                    total_value += float(
                        total.replace(",", "")
                    )
                except ValueError:
                    pass

            f.write(
                "\n" + "=" * 120 + "\n"
            )
            f.write("الإجماليات\n")
            f.write(
                f"إجمالي الكميات: "
                f"{total_qty:,.2f}\n"
            )
            f.write(
                f"إجمالي القيمة: "
                f"{total_value:,.2f} جنيه\n"
            )
            f.write("=" * 120 + "\n")

    def export_csv(self, file_path):
        import csv

        with open(
            file_path,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as f:
            writer = csv.writer(f)

            # CSV بالترتيب المنطقي العربي المطلوب
            writer.writerow([
                "الكود",
                "الصنف",
                "الوحدة",
                "الكمية",
                "السعر",
                "الإجمالي",
                "تاريخ الإضافة"
            ])

            for item in self.tree.get_children():
                values = self.tree.item(
                    item
                )["values"]

                # Treeview داخلياً معكوس
                writer.writerow([
                    values[6],
                    values[5],
                    values[4],
                    values[3],
                    values[2],
                    values[1],
                    values[0]
                ])

    # =========================================================
    # Copy / Context menu
    # =========================================================

    def copy_selected(self, event=None):
        selected = self.tree.selection()

        if not selected:
            return "break"

        lines = []

        for item in selected:
            values = self.tree.item(
                item
            )["values"]

            # النسخ بالترتيب البصري المطلوب
            visual_values = [
                values[6],  # الكود
                values[5],  # الصنف
                values[4],  # الوحدة
                values[3],  # الكمية
                values[2],  # السعر
                values[1],  # الإجمالي
                values[0],  # التاريخ
            ]

            lines.append(
                "\t".join(
                    map(str, visual_values)
                )
            )

        text = "\n".join(lines)

        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()

        return "break"

    def _copy_row(self, event=None):
        self.copy_selected()

    def _show_context_menu(self, event):
        try:
            row = self.tree.identify_row(
                event.y
            )

            if row:
                if row not in self.tree.selection():
                    self.tree.selection_set(row)

                self.context_menu.tk_popup(
                    event.x_root,
                    event.y_root
                )

        finally:
            try:
                self.context_menu.grab_release()
            except tk.TclError:
                pass

    # =========================================================
    # Lifecycle
    # =========================================================

    def on_show(self):
        self.search_var.set("")
        self.load_items()
        self.search_entry.focus_set()
