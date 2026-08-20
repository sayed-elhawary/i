# pages/withdraw_permission_page.py
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta
from config import COLORS, FONT, SEARCH_RESULT_LIMIT
from widgets import (create_header, card, label, entry, button,
                     build_tree, clear_tree, stat_tile, section_card,
                     AutocompleteEntry, FilterMixin, ScrollFrame, Modal)
from database import db_connect, search_items_multi, search_customers_multi
import sqlite3


class WithdrawPermissionPage(tk.Frame, FilterMixin):
    ACCENT = COLORS["warning"]

    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.current_item = None
        self.current_customer = None

        create_header(self, "➖ إذن صرف", controller.show_dashboard,
                      subtitle="تسجيل صرف كمية من المخزون (بيع)", accent=self.ACCENT)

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
                                 ("unit", "الوحدة", "📏"), ("balance", "الرصيد", "📊"), ("price", "سعر البيع", "💰")]:
            self.info_labels[key] = stat_tile(tiles, title, icon, self.ACCENT)

        # قسم العميل (بيع آجل)
        _, customer_body = section_card(inner, "بيانات العميل", "👤", 2, self.ACCENT)
        c_row = tk.Frame(customer_body, bg=COLORS["card"])
        c_row.pack(fill="x")

        button(c_row, "📋 عرض العملاء", self.choose_customer, bg=COLORS["info"],
               size=11, padx=10, pady=6).pack(side="left")

        # نوع البيع
        self.sale_type = tk.StringVar(value="نقدي")
        radio_frame = tk.Frame(c_row, bg=COLORS["card"])
        radio_frame.pack(side="left", padx=10)
        tk.Radiobutton(radio_frame, text="نقدي", variable=self.sale_type, value="نقدي",
                      bg=COLORS["card"], font=(FONT, 11)).pack(side="right", padx=5)
        tk.Radiobutton(radio_frame, text="آجل", variable=self.sale_type, value="آجل",
                      bg=COLORS["card"], font=(FONT, 11)).pack(side="right", padx=5)

        self.customer_search = AutocompleteEntry(
            c_row, lambda t: search_customers_multi(t, 8), self._on_customer_selected,
            "ابحث بالكود أو الاسم أو الهاتف (للبيع الآجل)", 40,
            lambda r: f"{r[1]} — كود: {r[0]}" + (f" — 📞 {r[2]}" if r[2] else "")
        )
        self.customer_search.pack(side="right", fill="x", expand=True, padx=(0, 8))

        self.customer_display = tk.Label(
            customer_body, text="لم يتم اختيار عميل (اختر للبيع الآجل)", font=(FONT, 12, "bold"),
            fg=COLORS["text_muted"], bg=COLORS["row_alt"], anchor="e", justify="right", padx=10, pady=8
        )
        self.customer_display.pack(fill="x", pady=(10, 0))

        # قسم الكمية
        _, action_body = section_card(inner, "الكمية والتأكيد", "🧾", 3, self.ACCENT)
        row1 = tk.Frame(action_body, bg=COLORS["card"])
        row1.pack(fill="x")
        label(row1, "المستلم:", size=12, bold=True, fg=COLORS["text_soft"], bg=COLORS["card"]).pack(side="right", padx=(0, 8))
        self.receiver_entry = entry(row1, width=30)
        self.receiver_entry.pack(side="right", ipady=4)

        row2 = tk.Frame(action_body, bg=COLORS["card"])
        row2.pack(fill="x", pady=(10, 0))
        button(row2, "💾 حفظ الصرف", self.withdraw_quantity, bg=self.ACCENT,
               size=12, padx=16, pady=8).pack(side="left")
        self.qty_entry = entry(row2, width=16, size=13)
        self.qty_entry.pack(side="right", padx=(0, 10), ipady=4)
        label(row2, "الكمية:", size=12, bold=True, fg=COLORS["text_soft"], bg=COLORS["card"]).pack(side="right")

        self._build_history(inner)
        self.load_history()

    def _build_history(self, parent):
        c = card(parent)
        c.pack(fill="x", pady=(4, 0))
        hdr = tk.Frame(c, bg=COLORS["card"])
        hdr.pack(fill="x", padx=16, pady=(10, 4))
        label(hdr, "📜 سجل أذونات الصرف", size=15, bold=True, bg=COLORS["card"]).pack(side="right")
        self.history_summary = tk.Label(hdr, text="", font=(FONT, 10), fg=COLORS["text_muted"], bg=COLORS["card"])
        self.history_summary.pack(side="left")

        columns = ("date", "code", "name", "quantity", "price", "total", "customer", "type")
        headings = {"date": "التاريخ", "code": "الكود", "name": "الاسم", "quantity": "الكمية",
                    "price": "السعر", "total": "الإجمالي", "customer": "العميل", "type": "النوع"}
        widths = {"date": 140, "code": 80, "name": 160, "quantity": 80, "price": 80, "total": 100, "customer": 150, "type": 70}
        table_wrap, self.history_tree = build_tree(c, columns, headings, widths, style="Big.Treeview", height=8)
        table_wrap.pack(fill="both", expand=True, padx=16, pady=(4, 12))

    def on_show(self):
        self.load_history()

    def _on_item_selected(self, row):
        # row = (code, name, unit, balance, price, purchase_price, created_at)
        self.current_item = row
        self.info_labels["code"].configure(text=row[0])
        self.info_labels["name"].configure(text=row[1])
        self.info_labels["unit"].configure(text=row[2])
        self.info_labels["balance"].configure(text=f"{row[3]:,.2f}")
        self.info_labels["price"].configure(text=f"{row[4]:,.2f}")

    def _on_customer_selected(self, row):
        self.set_customer(row[0], row[1], row[2], row[3] if len(row) > 3 else "")

    def choose_customer(self):
        win = tk.Toplevel(self)
        win.title("اختيار العميل")
        win.configure(bg=COLORS["bg"])
        win.transient(self)
        win.grab_set()
        w, h = 650, 420
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

        main = tk.Frame(win, bg="white")
        main.pack(fill="both", expand=True, padx=8, pady=8)
        label(main, "اختيار العميل", size=16, bold=True, bg="white").pack(anchor="e", padx=12, pady=(10, 6))

        search_var = tk.StringVar()

        def do_search():
            text = search_var.get().strip()
            clear_tree(tree)
            conn = db_connect()
            cur = conn.cursor()
            if text:
                cur.execute("SELECT code, name, phone, address FROM customers "
                            "WHERE code LIKE ? OR name LIKE ? OR phone LIKE ? OR address LIKE ? ORDER BY name LIMIT ?",
                            (f"%{text}%", f"%{text}%", f"%{text}%", f"%{text}%", SEARCH_RESULT_LIMIT))
            else:
                cur.execute("SELECT code, name, phone, address FROM customers ORDER BY name")
            for row in cur.fetchall():
                tree.insert("", "end", values=row)
            conn.close()

        search_var.trace_add("write", lambda *_: win.after(80, do_search))

        s_frame = tk.Frame(main, bg="white")
        s_frame.pack(fill="x", padx=12, pady=(0, 8))
        se = entry(s_frame, width=40)
        se.configure(textvariable=search_var)
        se.pack(side="right", ipady=3)

        columns = ("code", "name", "phone", "address")
        headings = {"code": "الكود", "name": "الاسم", "phone": "الهاتف", "address": "العنوان"}
        widths = {"code": 120, "name": 200, "phone": 150, "address": 250}
        table_wrap, tree = build_tree(main, columns, headings, widths)
        table_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        def select():
            sel = tree.selection()
            if not sel:
                return
            vals = tree.item(sel[0])["values"]
            self.set_customer(vals[0], vals[1], vals[2] if len(vals) > 2 else "", vals[3] if len(vals) > 3 else "")
            win.destroy()

        tree.bind("<Double-1>", lambda e: select())
        button(main, "اختيار", select, bg=COLORS["info"], size=11, padx=14, pady=6).pack(anchor="e", padx=12, pady=(0, 12))

        do_search()

    def set_customer(self, code, name, phone, address=""):
        self.current_customer = {"code": code, "name": name, "phone": phone, "address": address}
        display = f"✅ {name} — كود: {code}"
        if phone:
            display += f" — 📞 {phone}"
        if address:
            display += f" — 🏠 {address}"
        self.customer_display.configure(text=display, fg=COLORS["success_dark"], bg=COLORS["success_soft"])
        self.customer_search.set_text(name)

    def withdraw_quantity(self):
        if not self.current_item:
            messagebox.showwarning("تنبيه", "اختر صنفاً أولاً")
            return

        try:
            qty = float(self.qty_entry.get().strip())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("خطأ", "الكمية يجب أن تكون رقماً أكبر من صفر")
            return

        code, name, unit, balance, price, purchase_price, _ = self.current_item

        if qty > balance:
            messagebox.showerror("خطأ", f"الكمية المطلوبة ({qty:g}) أكبر من الرصيد ({balance:g} {unit})")
            return

        sale_type = self.sale_type.get()
        receiver = self.receiver_entry.get().strip() or "غير محدد"

        # التحقق من العميل في حالة البيع الآجل
        if sale_type == "آجل" and not self.current_customer:
            messagebox.showwarning("تنبيه", "اختر عميلاً للبيع الآجل")
            return

        new_balance = balance - qty
        total = qty * price
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            conn = db_connect()
            cur = conn.cursor()

            # تحديث رصيد الصنف
            cur.execute("UPDATE items SET balance=? WHERE code=?", (new_balance, code))

            # إذا كان بيع آجل، تحديث رصيد العميل (مدين)
            if sale_type == "آجل" and self.current_customer:
                cur.execute("UPDATE customers SET balance = balance + ? WHERE code=?", 
                           (total, self.current_customer["code"]))

            # إضافة المعاملة
            cur.execute("""
                INSERT INTO transactions 
                (item_code, item_name, transaction_type, quantity, price, purchase_price, total,
                 date, receiver, customer_code, customer_name, customer_phone, customer_address, sale_type, created_at) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (code, name, "صرف", qty, price, purchase_price, total, now,
                  receiver,
                  self.current_customer["code"] if self.current_customer else None,
                  self.current_customer["name"] if self.current_customer else None,
                  self.current_customer["phone"] if self.current_customer else None,
                  self.current_customer["address"] if self.current_customer else None,
                  sale_type, now))

            conn.commit()
            conn.close()

            # تحديث البيانات المعروضة
            self.current_item = (code, name, unit, new_balance, price, purchase_price, self.current_item[6])
            self.info_labels["balance"].configure(text=f"{new_balance:,.2f}")

            self.qty_entry.delete(0, "end")
            self.receiver_entry.delete(0, "end")

            msg = f"تم حفظ الصرف بنجاح\nالكمية: {qty:g} {unit}\nنوع البيع: {sale_type}"
            if sale_type == "آجل" and self.current_customer:
                msg += f"\nالعميل: {self.current_customer['name']}\nالإجمالي: {total:,.2f}"
            messagebox.showinfo("تم", msg)
            self.load_history()

        except sqlite3.Error as e:
            messagebox.showerror("خطأ", f"تعذر حفظ الحركة:\n{e}")

    def load_history(self, from_d=None, to_d=None):
        clear_tree(self.history_tree)
        conn = db_connect()
        cur = conn.cursor()
        query = """SELECT date, item_code, item_name, quantity, price, total, 
                  COALESCE(customer_name, receiver, ''),
                  COALESCE(sale_type, 'نقدي')
                  FROM transactions WHERE transaction_type='صرف'"""
        params = []
        if from_d:
            query += " AND date(created_at) >= ?"
            params.append(from_d)
        if to_d:
            query += " AND date(created_at) <= ?"
            params.append(to_d)
        query += " ORDER BY date DESC LIMIT 500"
        cur.execute(query, params)
        rows = cur.fetchall()
        conn.close()

        total_qty = total_val = 0.0
        for i, (date, code, name, qty, price, total, customer, sale_type) in enumerate(rows):
            total_qty += qty
            total_val += total
            tag = "odd" if i % 2 else "even"
            self.history_tree.insert("", "end",
                                     values=(date, code, name, f"{qty:,.2f}", 
                                            f"{price:,.2f}", f"{total:,.2f}", customer, sale_type),
                                     tags=(tag,))
        self.history_summary.configure(
            text=f"عدد الأذونات: {len(rows)} | إجمالي الكمية: {total_qty:,.2f} | إجمالي القيمة: {total_val:,.2f}"
        )

    def apply_filter(self):
        from_d, to_d = self.get_filter_dates()
        if from_d is None and to_d is None:
            return
        self.load_history(from_d, to_d)

    def clear_filter(self):
        self.from_date.delete(0, "end")
        self.from_date.insert(0, (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"))
        self.to_date.delete(0, "end")
        self.to_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.load_history()