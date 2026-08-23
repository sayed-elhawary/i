# pages/item_movement_page.py
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta
from config import COLORS
from widgets import (create_header, card, label, stat_tile, section_card,
                     AutocompleteEntry, FilterMixin, ScrollFrame, build_tree, clear_tree)
from database import db_connect, search_items_multi


class ItemMovementPage(tk.Frame, FilterMixin):
    ACCENT = COLORS.get("teal", "#3E7F90")

    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.current_item = None

        create_header(self, "📈 حركة الصنف", controller.show_dashboard,
                      subtitle="جميع عمليات الإضافة والصرف والمرتجعات والهالك والتسوية والتحويل", accent=self.ACCENT)

        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True, padx=15, pady=10)
        inner = scroll.inner

        self.setup_filter(inner, accent=self.ACCENT)

        _, item_body = section_card(inner, "اختيار الصنف", "🔎", 1, self.ACCENT)
        self.item_search = AutocompleteEntry(
            item_body, lambda t: search_items_multi(t, 8), self._on_item_selected,
            "اكتب اسم أو كود الصنف", 46,
            lambda r: f"{r[1]} — كود: {r[0]} — الرصيد: {r[3]:g} {r[2]}"
        )
        self.item_search.pack(fill="x")

        tiles = tk.Frame(item_body, bg=COLORS["card"])
        tiles.pack(fill="x", pady=(10, 0))
        self.info_labels = {}
        for key, title, icon in [("code", "الكود", "🏷"), ("name", "الاسم", "📦"),
                                 ("balance", "الرصيد", "📊"), ("in", "الوارد", "⬆️"), ("out", "المنصرف", "⬇️")]:
            self.info_labels[key] = stat_tile(tiles, title, icon, self.ACCENT)

        c = card(inner)
        c.pack(fill="both", expand=True, pady=(4, 0))
        hdr = tk.Frame(c, bg=COLORS["card"])
        hdr.pack(fill="x", padx=16, pady=(10, 4))
        label(hdr, "📜 سجل الحركة", size=15, bold=True, bg=COLORS["card"]).pack(side="right")

        columns = ("date", "type", "quantity", "price", "total", "party")
        headings = {"date": "التاريخ", "type": "النوع", "quantity": "الكمية",
                    "price": "السعر", "total": "الإجمالي", "party": "المورد/المستلم/السبب"}
        widths = {"date": 150, "type": 120, "quantity": 90, "price": 100, "total": 110, "party": 200}
        table_wrap, self.history_tree = build_tree(c, columns, headings, widths, style="Big.Treeview", height=12)
        table_wrap.pack(fill="both", expand=True, padx=16, pady=(4, 12))

        # ألوان للأنواع المختلفة (استخدام ألوان موجودة في COLORS)
        self.history_tree.tag_configure("in_row", foreground=COLORS.get("success_dark", "#2F806C"))
        self.history_tree.tag_configure("out_row", foreground=COLORS.get("warning_dark", "#B87932"))
        self.history_tree.tag_configure("return_in_row", foreground=COLORS.get("danger_dark", "#B85C5C"))
        self.history_tree.tag_configure("return_out_row", foreground=COLORS.get("purple", "#695D99"))
        self.history_tree.tag_configure("adjustment_row", foreground=COLORS.get("orange", "#E67E22"))  # نضيف مفتاح orange
        self.history_tree.tag_configure("wastage_row", foreground=COLORS.get("red", "#C0392B"))
        self.history_tree.tag_configure("transfer_row", foreground=COLORS.get("cyan", "#3E7F90"))

    def on_show(self):
        if self.current_item:
            self.load_movement(self.current_item[0])

    def _on_item_selected(self, row):
        self.current_item = row
        self.info_labels["code"].configure(text=row[0])
        self.info_labels["name"].configure(text=row[1])
        self.info_labels["balance"].configure(text=f"{row[3]:,.2f}")
        self.load_movement(row[0])

    def load_movement(self, item_code, from_d=None, to_d=None):
        clear_tree(self.history_tree)
        conn = db_connect()
        cur = conn.cursor()

        # 1) حركات الإضافة والصرف من transactions
        query_trans = """
            SELECT date, transaction_type, quantity, price, 
                   COALESCE(supplier_name, receiver, source, '') as party,
                   'transaction' as src
            FROM transactions 
            WHERE item_code = ?
        """
        params = [item_code]

        # 2) المرتجعات من returns
        query_returns = """
            SELECT return_date, 
                   CASE WHEN original_transaction_type = 'إضافة' THEN 'مرتجع إضافة' ELSE 'مرتجع صرف' END as type,
                   quantity, price, reason as party,
                   'return' as src
            FROM returns 
            WHERE item_code = ?
        """
        params_returns = [item_code]

        # 3) الهالك من wastage
        query_wastage = """
            SELECT date, 'هالك' as type, quantity, 0 as price, reason as party, 'wastage' as src
            FROM wastage
            WHERE item_code = ?
        """
        params_wastage = [item_code]

        # 4) التسويات من adjustments
        query_adjustments = """
            SELECT date, 'تسوية' as type, adjustment as quantity, 0 as price, reason as party, 'adjustment' as src
            FROM adjustments
            WHERE item_code = ?
        """
        params_adjustments = [item_code]

        # 5) التحويلات من transfers (مع اسم المخزن)
        query_transfers = """
            SELECT t.date, 'تحويل' as type, t.quantity, 0 as price, 
                   s.name as party, 'transfer' as src
            FROM transfers t
            INNER JOIN stores s ON t.store_id = s.id
            WHERE t.item_code = ?
        """
        params_transfers = [item_code]

        # تطبيق الفلترة الزمنية على كل استعلام
        if from_d:
            query_trans += " AND date(created_at) >= ?"
            params.append(from_d)
            query_returns += " AND return_date >= ?"
            params_returns.append(from_d)
            query_wastage += " AND date >= ?"
            params_wastage.append(from_d)
            query_adjustments += " AND date >= ?"
            params_adjustments.append(from_d)
            query_transfers += " AND t.date >= ?"
            params_transfers.append(from_d)

        if to_d:
            query_trans += " AND date(created_at) <= ?"
            params.append(to_d)
            query_returns += " AND return_date <= ?"
            params_returns.append(to_d)
            query_wastage += " AND date <= ?"
            params_wastage.append(to_d)
            query_adjustments += " AND date <= ?"
            params_adjustments.append(to_d)
            query_transfers += " AND t.date <= ?"
            params_transfers.append(to_d)

        # تنفيذ الاستعلامات وجمع النتائج
        all_movements = []

        # تنفيذ استعلامات
        cur.execute(query_trans, params)
        for row in cur.fetchall():
            all_movements.append(row)

        cur.execute(query_returns, params_returns)
        for row in cur.fetchall():
            all_movements.append(row)

        cur.execute(query_wastage, params_wastage)
        for row in cur.fetchall():
            all_movements.append(row)

        cur.execute(query_adjustments, params_adjustments)
        for row in cur.fetchall():
            all_movements.append(row)

        cur.execute(query_transfers, params_transfers)
        for row in cur.fetchall():
            all_movements.append(row)

        conn.close()

        # ترتيب حسب التاريخ تنازلياً
        all_movements.sort(key=lambda x: x[0], reverse=True)

        total_in = total_out = 0.0

        for i, (date, ttype, qty, price, party, src) in enumerate(all_movements):
            total = qty * price
            base_tag = "odd" if i % 2 else "even"

            # تحديد نوع الحركة وعلامة الكمية
            if ttype == "إضافة":
                total_in += qty
                type_tag = "in_row"
                qty_display = f"+{qty:,.2f}"
            elif ttype == "صرف":
                total_out += qty
                type_tag = "out_row"
                qty_display = f"-{qty:,.2f}"
            elif ttype == "مرتجع إضافة":
                total_out += qty  # مرتجع إضافة ينقص الرصيد
                type_tag = "return_in_row"
                qty_display = f"-{qty:,.2f} (مرتجع)"
            elif ttype == "مرتجع صرف":
                total_in += qty  # مرتجع صرف يزيد الرصيد
                type_tag = "return_out_row"
                qty_display = f"+{qty:,.2f} (مرتجع)"
            elif ttype == "هالك":
                total_out += qty
                type_tag = "wastage_row"
                qty_display = f"-{qty:,.2f} (هالك)"
            elif ttype == "تسوية":
                # التسوية قد تكون موجبة أو سالبة
                if qty >= 0:
                    total_in += qty
                    type_tag = "adjustment_row"
                    qty_display = f"+{qty:,.2f} (تسوية)"
                else:
                    total_out += abs(qty)
                    type_tag = "adjustment_row"
                    qty_display = f"{qty:,.2f} (تسوية)"  # تظهر سالبة
            elif ttype == "تحويل":
                total_out += qty  # التحويل ينقص من المخزن الرئيسي
                type_tag = "transfer_row"
                qty_display = f"-{qty:,.2f} (تحويل)"
            else:
                type_tag = "even"
                qty_display = f"{qty:,.2f}"

            self.history_tree.insert(
                "", "end",
                values=(
                    date[:10] if date else "-",
                    ttype,
                    qty_display,
                    f"{price:,.2f}",
                    f"{total:,.2f}",
                    party or "-"
                ),
                tags=(base_tag, type_tag)
            )

        # تحديث إحصائيات الوارد والمنصرف
        self.info_labels["in"].configure(text=f"{total_in:,.2f}")
        self.info_labels["out"].configure(text=f"{total_out:,.2f}")

    def apply_filter(self):
        if not self.current_item:
            messagebox.showwarning("تنبيه", "اختر صنفاً أولاً")
            return
        from_d, to_d = self.get_filter_dates()
        if from_d is None and to_d is None:
            return
        self.load_movement(self.current_item[0], from_d, to_d)

    def clear_filter(self):
        self.from_date.delete(0, "end")
        self.from_date.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
        self.to_date.delete(0, "end")
        self.to_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        if self.current_item:
            self.load_movement(self.current_item[0])