# pages/customers_page.py
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
from config import COLORS, AUTOCOMPLETE_DELAY_MS, SEARCH_RESULT_LIMIT
from widgets import (create_header, card, label, entry, button,
                     build_tree, clear_tree, Modal)
from database import db_connect
import sqlite3


class CustomersPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller

        create_header(self, "👤 سجل العملاء", controller.show_dashboard)

        content = tk.Frame(self, bg=COLORS["bg"])
        content.pack(expand=True, fill="both", padx=25, pady=15)

        search_frame = card(content)
        search_frame.pack(fill="x", pady=(0, 10))
        inner = tk.Frame(search_frame, bg="white")
        inner.pack(fill="x", padx=16, pady=8)

        label(inner, "بحث:", size=12, bold=True, fg=COLORS["text_soft"], bg="white").pack(side="right", padx=(0, 8))
        self.search_var = tk.StringVar()
        self._search_job = None
        self.search_var.trace_add("write", self._schedule_search)
        se = entry(inner, width=40)
        se.configure(textvariable=self.search_var)
        se.pack(side="right", ipady=4)

        columns = ("code", "name", "phone", "address", "balance", "created_at")
        headings = {"code": "الكود", "name": "الاسم", "phone": "الهاتف", "address": "العنوان", "balance": "الرصيد", "created_at": "تاريخ الإنشاء"}
        widths = {"code": 120, "name": 200, "phone": 150, "address": 200, "balance": 120, "created_at": 150}

        table_card = card(content)
        table_card.pack(expand=True, fill="both")
        table_wrap, self.tree = build_tree(table_card, columns, headings, widths)
        table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(self, bg=COLORS["bg"])
        btn_frame.pack(fill="x", padx=25, pady=(10, 12))

        button(btn_frame, "👤 إضافة عميل", self.add_customer, bg=COLORS["info"], size=11, padx=12, pady=6).pack(side="right", padx=4)
        button(btn_frame, "✏️ تعديل", self.edit_customer, bg=COLORS["primary"], size=11, padx=12, pady=6).pack(side="right", padx=4)
        button(btn_frame, "🗑️ حذف", self.delete_customer, bg=COLORS["danger"], size=11, padx=12, pady=6).pack(side="right", padx=4)

        self.load_customers()

    def on_show(self):
        self.load_customers()

    def load_customers(self):
        clear_tree(self.tree)
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("SELECT code, name, phone, address, balance, created_at FROM customers ORDER BY code")
        rows = cur.fetchall()
        conn.close()
        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=row, tags=(tag,))

    def _schedule_search(self, *_):
        if self._search_job is not None:
            try:
                self.after_cancel(self._search_job)
            except Exception:
                pass
        self._search_job = self.after(AUTOCOMPLETE_DELAY_MS, self.search_customers)

    def search_customers(self):
        text = self.search_var.get().strip()
        clear_tree(self.tree)
        conn = db_connect()
        cur = conn.cursor()
        if text:
            cur.execute("SELECT code, name, phone, address, balance, created_at FROM customers "
                        "WHERE code LIKE ? OR name LIKE ? OR phone LIKE ? OR address LIKE ? ORDER BY code LIMIT ?",
                        (f"%{text}%", f"%{text}%", f"%{text}%", f"%{text}%", SEARCH_RESULT_LIMIT))
        else:
            cur.execute("SELECT code, name, phone, address, balance, created_at FROM customers ORDER BY code")
        rows = cur.fetchall()
        conn.close()
        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=row, tags=(tag,))

    def add_customer(self):
        modal = Modal(self, "إضافة عميل", 440, 460)
        code = modal.add_field("كود العميل", required=True)
        name = modal.add_field("اسم العميل", required=True)
        phone = modal.add_field("رقم الهاتف")
        address = modal.add_field("العنوان")

        def save():
            c, n, p, a = code.get().strip(), name.get().strip(), phone.get().strip(), address.get().strip()
            if not c or not n:
                messagebox.showerror("خطأ", "الكود والاسم مطلوبان")
                return
            try:
                conn = db_connect()
                cur = conn.cursor()
                cur.execute("INSERT INTO customers (code, name, phone, address, balance, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                            (c, n, p, a, 0, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                conn.commit()
                conn.close()
                modal.destroy()
                self.load_customers()
                messagebox.showinfo("تم", "تمت إضافة العميل")
            except sqlite3.IntegrityError:
                messagebox.showerror("خطأ", "كود العميل موجود بالفعل")

        modal.add_button("حفظ", save, color=COLORS["info"])

    def edit_customer(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("تنبيه", "اختر عميلاً أولاً")
            return
        values = self.tree.item(sel[0])["values"]
        modal = Modal(self, "تعديل العميل", 440, 460)
        code = modal.add_field("كود العميل", required=True)
        code.insert(0, values[0])
        code.configure(state="disabled")
        name = modal.add_field("اسم العميل", required=True)
        name.insert(0, values[1])
        phone = modal.add_field("رقم الهاتف")
        phone.insert(0, values[2] if values[2] else "")
        address = modal.add_field("العنوان")
        address.insert(0, values[3] if values[3] else "")

        def update():
            n, p, a = name.get().strip(), phone.get().strip(), address.get().strip()
            if not n:
                messagebox.showerror("خطأ", "اسم العميل مطلوب")
                return
            conn = db_connect()
            cur = conn.cursor()
            cur.execute("UPDATE customers SET name=?, phone=?, address=? WHERE code=?", (n, p, a, values[0]))
            conn.commit()
            conn.close()
            modal.destroy()
            self.load_customers()
            messagebox.showinfo("تم", "تم تحديث العميل")

        modal.add_button("تحديث", update, color=COLORS["primary"])

    def delete_customer(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("تنبيه", "اختر عميلاً أولاً")
            return
        code = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("تأكيد", f"هل تريد حذف العميل {code}؟"):
            conn = db_connect()
            cur = conn.cursor()
            cur.execute("DELETE FROM customers WHERE code=?", (code,))
            conn.commit()
            conn.close()
            self.load_customers()
            messagebox.showinfo("تم", "تم حذف العميل")