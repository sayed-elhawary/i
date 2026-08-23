# pages/inventory_page.py
import tkinter as tk
from config import COLORS, SEARCH_RESULT_LIMIT
from widgets import (create_header, card, label, entry, stat_tile,
                     build_tree, clear_tree, ScrollFrame)
from database import db_connect, get_wastage_summary, get_adjustments_summary, get_transfers_summary


class InventoryPage(tk.Frame):
    ACCENT = COLORS["purple"]

    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller

        create_header(self, "📊 الجرد", controller.show_dashboard,
                      subtitle="أرصدة وقيم المخزون الحالية مع المرتجعات والهالك والتسوية والتحويل", accent=self.ACCENT)

        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True, padx=15, pady=10)
        inner = scroll.inner

        summary = tk.Frame(inner, bg=COLORS["bg"])
        summary.pack(fill="x", pady=(0, 10))
        self.summary_tiles = {}
        for key, title, icon in [("count", "عدد الأصناف", "📦"), ("qty", "إجمالي الكميات", "🔢"),
                                 ("value", "قيمة المخزون", "💰"), ("returns", "صافي المرتجعات", "↩"),
                                 ("wastage", "إجمالي الهالك", "💔"), ("adjustments", "صافي التسوية", "⚖️"),
                                 ("transfers", "إجمالي التحويلات", "📦➡️")]:
            self.summary_tiles[key] = stat_tile(summary, title, icon, self.ACCENT)

        search_frame = card(inner)
        search_frame.pack(fill="x", pady=(0, 10))
        s_inner = tk.Frame(search_frame, bg="white")
        s_inner.pack(fill="x", padx=16, pady=8)
        label(s_inner, "🔎 بحث:", size=12, bold=True, fg=COLORS["text_soft"], bg="white").pack(side="right", padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.after(80, self.load_data))
        se = entry(s_inner, width=40)
        se.configure(textvariable=self.search_var)
        se.pack(side="right", ipady=4)

        c = card(inner)
        c.pack(fill="both", expand=True)
        columns = ("code", "name", "unit", "balance", "price", "total_value",
                   "return_in", "return_out", "return_net",
                   "wastage", "adjustment_net", "transfers", "net_change")
        headings = {
            "code": "الكود",
            "name": "الاسم",
            "unit": "الوحدة",
            "balance": "الرصيد",
            "price": "السعر",
            "total_value": "القيمة الإجمالية",
            "return_in": "مرتجع وارد",
            "return_out": "مرتجع صادر",
            "return_net": "صافي المرتجعات",
            "wastage": "الهالك",
            "adjustment_net": "صافي التسوية",
            "transfers": "التحويلات",
            "net_change": "صافي التغير"
        }
        widths = {
            "code": 80,
            "name": 150,
            "unit": 60,
            "balance": 100,
            "price": 80,
            "total_value": 120,
            "return_in": 100,
            "return_out": 100,
            "return_net": 100,
            "wastage": 90,
            "adjustment_net": 100,
            "transfers": 100,
            "net_change": 100
        }
        table_wrap, self.tree = build_tree(c, columns, headings, widths, style="Big.Treeview")
        table_wrap.pack(fill="both", expand=True, padx=12, pady=12)

        self.load_data()

    def on_show(self):
        self.load_data()

    def load_data(self):
        clear_tree(self.tree)
        text = self.search_var.get().strip()
        conn = db_connect()
        cur = conn.cursor()

        # استعلام أساسي للأصناف
        if text:
            cur.execute("""
                SELECT code, name, unit, balance, price
                FROM items
                WHERE code LIKE ? OR name LIKE ?
                ORDER BY name LIMIT ?
            """, (f"%{text}%", f"%{text}%", SEARCH_RESULT_LIMIT))
        else:
            cur.execute("SELECT code, name, unit, balance, price FROM items ORDER BY name")

        rows = cur.fetchall()

        # جمع بيانات المرتجعات لكل صنف
        returns_data = {}
        if rows:
            codes = [r[0] for r in rows]
            placeholders = ','.join('?' * len(codes))

            # مرتجعات إضافة (تنقص الرصيد) - تعتبر مرتجع صادر من المخزون
            cur.execute(f"""
                SELECT item_code, COALESCE(SUM(quantity), 0)
                FROM returns
                WHERE original_transaction_type = 'إضافة' AND item_code IN ({placeholders})
                GROUP BY item_code
            """, codes)
            for code, qty in cur.fetchall():
                returns_data.setdefault(code, {})['return_out'] = qty

            # مرتجعات صرف (تزيد الرصيد) - تعتبر مرتجع وارد للمخزون
            cur.execute(f"""
                SELECT item_code, COALESCE(SUM(quantity), 0)
                FROM returns
                WHERE original_transaction_type = 'صرف' AND item_code IN ({placeholders})
                GROUP BY item_code
            """, codes)
            for code, qty in cur.fetchall():
                returns_data.setdefault(code, {})['return_in'] = qty

        conn.close()

        # الآن نجمع بيانات الهالك والتسوية والتحويل باستخدام الدوال الجديدة
        wastage_data = {}
        adj_data = {}
        transfers_data = {}

        if rows:
            codes = [r[0] for r in rows]
            # الهالك
            for code in codes:
                rows_w = get_wastage_summary(code)
                if rows_w and rows_w[0][0]:
                    wastage_data[code] = rows_w[0][0]
            # التسوية
            for code in codes:
                rows_a = get_adjustments_summary(code)
                if rows_a and rows_a[0][0]:
                    adj_data[code] = rows_a[0][0]  # صافي التسوية (موجب زيادة، سالب نقص)
            # التحويل
            for code in codes:
                rows_t = get_transfers_summary(code)
                if rows_t and rows_t[0][0]:
                    transfers_data[code] = rows_t[0][0]  # الكمية المحولة (كلها نقص)

        total_qty = total_val = total_return_in = total_return_out = 0.0
        total_wastage = total_adjustment = total_transfers = 0.0

        for i, (code, name, unit, balance, price) in enumerate(rows):
            val = balance * price
            total_qty += balance
            total_val += val

            ret_in = returns_data.get(code, {}).get('return_in', 0)
            ret_out = returns_data.get(code, {}).get('return_out', 0)
            ret_net = ret_in - ret_out  # صافي المرتجعات (موجب يعني زيادة في المخزون)

            wastage_qty = wastage_data.get(code, 0)
            adj_net = adj_data.get(code, 0)  # صافي التسوية
            transfer_qty = transfers_data.get(code, 0)

            # صافي التغير = المرتجعات - الهالك + التسوية - التحويلات
            net_change = ret_net - wastage_qty + adj_net - transfer_qty

            total_return_in += ret_in
            total_return_out += ret_out
            total_wastage += wastage_qty
            total_adjustment += adj_net
            total_transfers += transfer_qty

            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=(
                code,
                name,
                unit,
                f"{balance:,.2f}",
                f"{price:,.2f}",
                f"{val:,.2f}",
                f"{ret_in:,.2f}",
                f"{ret_out:,.2f}",
                f"{ret_net:,.2f}",
                f"{wastage_qty:,.2f}",
                f"{adj_net:,.2f}",
                f"{transfer_qty:,.2f}",
                f"{net_change:,.2f}"
            ), tags=(tag,))

        self.summary_tiles["count"].configure(text=str(len(rows)))
        self.summary_tiles["qty"].configure(text=f"{total_qty:,.2f}")
        self.summary_tiles["value"].configure(text=f"{total_val:,.2f}")
        self.summary_tiles["returns"].configure(text=f"{total_return_in - total_return_out:,.2f}")
        self.summary_tiles["wastage"].configure(text=f"{total_wastage:,.2f}")
        self.summary_tiles["adjustments"].configure(text=f"{total_adjustment:,.2f}")
        self.summary_tiles["transfers"].configure(text=f"{total_transfers:,.2f}")