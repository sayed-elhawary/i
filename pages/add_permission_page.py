# pages/add_permission_page.py
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta
from config import COLORS, SEARCH_RESULT_LIMIT, FONT
from widgets import (create_header, card, label, entry, button,
                     build_tree, clear_tree, stat_tile, section_card,
                     AutocompleteEntry, FilterMixin, ScrollFrame, Modal)
from database import db_connect, search_items_multi, search_suppliers_multi
import sqlite3


class AddPermissionPage(tk.Frame, FilterMixin):
    ACCENT = COLORS["success"]

    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.current_item = None
        self.current_supplier = None

        create_header(self, "➕ إذن إضافة", controller.show_dashboard,
                      subtitle="تسجيل توريد كمية جديدة", accent=self.ACCENT)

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
        self.item_labels = {}
        for key, title, icon in [("code", "الكود", "🏷"), ("name", "الاسم", "📦"),
                                 ("unit", "الوحدة", "📏"), ("balance", "الرصيد", "📊"), 
                                 ("price", "سعر البيع", "💰"), ("purchase_price", "سعر الشراء", "💲")]:
            self.item_labels[key] = stat_tile(tiles, title, icon, self.ACCENT)

        _, supplier_body = section_card(inner, "بيانات المورد", "🏢", 2, self.ACCENT)
        s_row = tk.Frame(supplier_body, bg=COLORS["card"])
        s_row.pack(fill="x")

        button(s_row, "📋 عرض الموردين", self.choose_supplier, bg=COLORS["cyan"],
               size=11, padx=10, pady=6).pack(side="left")

        self.supplier_search = AutocompleteEntry(
            s_row, lambda t: search_suppliers_multi(t, 8), self._on_supplier_selected,
            "ابحث بالكود أو الاسم أو الهاتف أو العنوان", 44,
            lambda r: f"{r[1]} — كود: {r[0]}" + (f" — 📞 {r[2]}" if r[2] else "") + (f" — {r[3]}" if r[3] else "")
        )
        self.supplier_search.pack(side="right", fill="x", expand=True, padx=(0, 8))

        self.supplier_display = tk.Label(
            supplier_body, text="لم يتم اختيار مورد بعد", font=(FONT, 12, "bold"),
            fg=COLORS["text_muted"], bg=COLORS["row_alt"], anchor="e", justify="right", padx=10, pady=8
        )
        self.supplier_display.pack(fill="x", pady=(10, 0))

        _, qty_body = section_card(inner, "الكمية والتأكيد", "🧮", 3, self.ACCENT)
        q_row = tk.Frame(qty_body, bg=COLORS["card"])
        q_row.pack(fill="x")

        button(q_row, "💾 حفظ الإذن", self.add_quantity, bg=self.ACCENT,
               size=12, padx=16, pady=8).pack(side="left")

        # حقل الكمية
        self.qty_entry = entry(q_row, width=16, size=13)
        self.qty_entry.pack(side="right", padx=(0, 10), ipady=4)
        label(q_row, "الكمية:", size=12, bold=True, fg=COLORS["text_soft"], bg=COLORS["card"]).pack(side="right")

        # حقل سعر الشراء
        price_row = tk.Frame(qty_body, bg=COLORS["card"])
        price_row.pack(fill="x", pady=(10, 0))
        
        self.purchase_price_entry = entry(price_row, width=16, size=13)
        self.purchase_price_entry.pack(side="right", padx=(0, 10), ipady=4)
        label(price_row, "سعر الشراء:", size=12, bold=True, fg=COLORS["text_soft"], bg=COLORS["card"]).pack(side="right")

        self._build_history(inner)
        self.load_history()

    def _build_history(self, parent):
        c = card(parent)
        c.pack(fill="x", pady=(4, 0))

        hdr = tk.Frame(c, bg=COLORS["card"])
        hdr.pack(fill="x", padx=16, pady=(10, 4))
        label(hdr, "📜 سجل أذونات الإضافة", size=15, bold=True, bg=COLORS["card"]).pack(side="right")
        self.history_summary = tk.Label(hdr, text="", font=(FONT, 10), fg=COLORS["text_muted"], bg=COLORS["card"])
        self.history_summary.pack(side="left")

        columns = ("date", "code", "name", "quantity", "price", "total", "supplier")
        headings = {"date": "التاريخ", "code": "الكود", "name": "الاسم", "quantity": "الكمية",
                    "price": "سعر الشراء", "total": "الإجمالي", "supplier": "المورد"}
        widths = {"date": 150, "code": 90, "name": 190, "quantity": 90, "price": 100, "total": 110, "supplier": 170}
        table_wrap, self.history_tree = build_tree(c, columns, headings, widths, style="Big.Treeview", height=8)
        table_wrap.pack(fill="both", expand=True, padx=16, pady=(4, 12))

    def on_show(self):
        self.load_history()

    def _on_item_selected(self, row):
        # row = (code, name, unit, balance, price, purchase_price, created_at)
        self.current_item = row
        self.item_labels["code"].configure(text=row[0])
        self.item_labels["name"].configure(text=row[1])
        self.item_labels["unit"].configure(text=row[2])
        self.item_labels["balance"].configure(text=f"{row[3]:,.2f}")
        self.item_labels["price"].configure(text=f"{row[4]:,.2f}")
        # عرض سعر الشراء الحالي
        purchase_price = row[5] if len(row) > 5 else 0
        self.item_labels["purchase_price"].configure(text=f"{purchase_price:,.2f}")
        # تعبئة حقل سعر الشراء بالسعر الحالي
        self.purchase_price_entry.delete(0, "end")
        self.purchase_price_entry.insert(0, f"{purchase_price:.2f}")

    def _on_supplier_selected(self, row):
        self.set_supplier(row[0], row[1], row[2], row[3] if len(row) > 3 else "")

    def choose_supplier(self):
        win = tk.Toplevel(self)
        win.title("اختيار المورد")
        win.configure(bg=COLORS["bg"])
        win.transient(self)
        win.grab_set()
        w, h = 650, 420
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

        main = tk.Frame(win, bg="white")
        main.pack(fill="both", expand=True, padx=8, pady=8)
        label(main, "اختيار المورد", size=16, bold=True, bg="white").pack(anchor="e", padx=12, pady=(10, 6))

        search_var = tk.StringVar()

        def do_search():
            text = search_var.get().strip()
            clear_tree(tree)
            conn = db_connect()
            cur = conn.cursor()
            if text:
                cur.execute("SELECT code, name, phone, address FROM suppliers "
                            "WHERE code LIKE ? OR name LIKE ? OR phone LIKE ? OR address LIKE ? ORDER BY name LIMIT ?",
                            (f"%{text}%", f"%{text}%", f"%{text}%", f"%{text}%", SEARCH_RESULT_LIMIT))
            else:
                cur.execute("SELECT code, name, phone, address FROM suppliers ORDER BY name")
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
            self.set_supplier(vals[0], vals[1], vals[2] if len(vals) > 2 else "", vals[3] if len(vals) > 3 else "")
            win.destroy()

        tree.bind("<Double-1>", lambda e: select())
        button(main, "اختيار", select, bg=COLORS["cyan"], size=11, padx=14, pady=6).pack(anchor="e", padx=12, pady=(0, 12))

        do_search()

    def set_supplier(self, code, name, phone, address=""):
        self.current_supplier = {"code": code, "name": name, "phone": phone, "address": address}
        display = f"✅ {name} — كود: {code}"
        if phone:
            display += f" — 📞 {phone}"
        if address:
            display += f" — 🏠 {address}"
        self.supplier_display.configure(text=display, fg=COLORS["success_dark"], bg=COLORS["success_soft"])
        self.supplier_search.set_text(name)

    def add_quantity(self):
        if not self.current_item:
            messagebox.showwarning("تنبيه", "اختر صنفاً أولاً")
            return
        if not self.current_supplier:
            messagebox.showwarning("تنبيه", "اختر مورداً أولاً")
            return

        try:
            qty = float(self.qty_entry.get().strip())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("خطأ", "الكمية يجب أن تكون رقماً أكبر من صفر")
            return

        try:
            purchase_price = float(self.purchase_price_entry.get().strip())
            if purchase_price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("خطأ", "سعر الشراء يجب أن يكون رقماً غير سالب")
            return

        # row = (code, name, unit, balance, price, old_purchase_price, created_at)
        code, name, unit, balance, price, old_purchase_price, _ = self.current_item
        new_balance = balance + qty
        total = qty * purchase_price
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            conn = db_connect()
            cur = conn.cursor()
            
            # تحديث رصيد الصنف وسعر الشراء
            cur.execute("UPDATE items SET balance=?, purchase_price=? WHERE code=?", 
                       (new_balance, purchase_price, code))
            
            # تحديث رصيد المورد (دائن - يزيد رصيد المورد)
            cur.execute("UPDATE suppliers SET balance = balance + ? WHERE code=?", 
                       (total, self.current_supplier["code"]))
            
            # إضافة المعاملة
            cur.execute("""
                INSERT INTO transactions 
                (item_code, item_name, transaction_type, quantity, price, purchase_price, total,
                 date, source, supplier_code, supplier_name, supplier_phone, supplier_address, created_at) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (code, name, "إضافة", qty, price, purchase_price, total, now,
                  self.current_supplier["name"], self.current_supplier["code"], 
                  self.current_supplier["name"], self.current_supplier["phone"], 
                  self.current_supplier["address"], now))
            
            conn.commit()
            conn.close()

            # تحديث البيانات المعروضة
            self.current_item = (code, name, unit, new_balance, price, purchase_price, self.current_item[6])
            self.item_labels["balance"].configure(text=f"{new_balance:,.2f}")
            self.item_labels["purchase_price"].configure(text=f"{purchase_price:,.2f}")
            
            self.qty_entry.delete(0, "end")
            self.purchase_price_entry.delete(0, "end")
            
            messagebox.showinfo("تم", f"تم حفظ الإذن بنجاح\n"
                                   f"الكمية: {qty:g} {unit}\n"
                                   f"سعر الشراء: {purchase_price:,.2f}\n"
                                   f"الإجمالي: {total:,.2f}")
            self.load_history()
            
        except sqlite3.Error as e:
            messagebox.showerror("خطأ", f"تعذر حفظ الحركة:\n{e}")

    def load_history(self, from_d=None, to_d=None):
        clear_tree(self.history_tree)
        conn = db_connect()
        cur = conn.cursor()
        query = """SELECT date, item_code, item_name, quantity, purchase_price, 
                  total, COALESCE(supplier_name, source, '') 
                  FROM transactions WHERE transaction_type='إضافة'"""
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
        for i, (date, code, name, qty, price, total, supplier) in enumerate(rows):
            total_qty += qty
            total_val += total
            tag = "odd" if i % 2 else "even"
            self.history_tree.insert("", "end",
                                     values=(date, code, name, f"{qty:,.2f}", 
                                            f"{price:,.2f}", f"{total:,.2f}", supplier),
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