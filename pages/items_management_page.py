# pages/items_management_page.py
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
from config import COLORS, AUTOCOMPLETE_DELAY_MS, SEARCH_RESULT_LIMIT
from widgets import (create_header, card, label, entry, button,
                     build_tree, clear_tree, Modal, darken)
from database import db_connect


class ItemsManagementPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller

        create_header(self, "📦 إدارة الأصناف", controller.show_dashboard)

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

        columns = ("code", "name", "unit", "balance", "price")
        headings = {"code": "الكود", "name": "الاسم", "unit": "الوحدة", "balance": "الرصيد", "price": "السعر"}
        widths = {"code": 120, "name": 250, "unit": 100, "balance": 130, "price": 130}

        table_card = card(content)
        table_card.pack(expand=True, fill="both")
        table_wrap, self.tree = build_tree(table_card, columns, headings, widths)
        table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(self, bg=COLORS["bg"])
        btn_frame.pack(fill="x", padx=25, pady=(10, 12))

        button(btn_frame, "➕ إضافة", self.add_item, bg=COLORS["success"], size=11, padx=12, pady=6).pack(side="right", padx=4)
        button(btn_frame, "✏️ تعديل", self.edit_item, bg=COLORS["primary"], size=11, padx=12, pady=6).pack(side="right", padx=4)
        button(btn_frame, "🗑️ حذف", self.delete_item, bg=COLORS["danger"], size=11, padx=12, pady=6).pack(side="right", padx=4)

        self.load_data()

    def on_show(self):
        self.load_data()

    def load_data(self):
        clear_tree(self.tree)
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("SELECT code, name, unit, balance, price FROM items ORDER BY code")
        rows = cur.fetchall()
        conn.close()
        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=(row[0], row[1], row[2], f"{row[3]:.2f}", f"{row[4]:.2f}"), tags=(tag,))

    def _schedule_search(self, *_):
        if self._search_job is not None:
            try:
                self.after_cancel(self._search_job)
            except Exception:
                pass
        self._search_job = self.after(AUTOCOMPLETE_DELAY_MS, self.search_items)

    def search_items(self):
        text = self.search_var.get().strip()
        clear_tree(self.tree)
        conn = db_connect()
        cur = conn.cursor()
        if text:
            cur.execute("SELECT code, name, unit, balance, price FROM items "
                        "WHERE code LIKE ? OR name LIKE ? ORDER BY code LIMIT ?",
                        (f"%{text}%", f"%{text}%", SEARCH_RESULT_LIMIT))
        else:
            cur.execute("SELECT code, name, unit, balance, price FROM items ORDER BY code")
        rows = cur.fetchall()
        conn.close()
        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=(row[0], row[1], row[2], f"{row[3]:.2f}", f"{row[4]:.2f}"), tags=(tag,))

    def add_item(self):
        modal = Modal(self, "إضافة صنف جديد", 460, 500)
        fields = {}
        for lbl, key in [("كود الصنف", "code"), ("اسم الصنف", "name"),
                         ("الوحدة", "unit"), ("الرصيد الافتتاحي", "balance"), ("السعر", "price")]:
            fields[key] = modal.add_field(lbl, required=True)

        def save():
            data = {k: e.get().strip() for k, e in fields.items()}
            if not all(data.values()):
                messagebox.showerror("خطأ", "جميع الحقول مطلوبة")
                return
            try:
                bal = float(data["balance"])
                price = float(data["price"])
                conn = db_connect()
                cur = conn.cursor()
                cur.execute("INSERT INTO items (code, name, unit, balance, price, created_at) "
                            "VALUES (?, ?, ?, ?, ?, ?)",
                            (data["code"], data["name"], data["unit"], bal, price,
                             datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                conn.commit()
                conn.close()
                modal.destroy()
                self.load_data()
                messagebox.showinfo("تم", "تمت إضافة الصنف بنجاح")
            except sqlite3.IntegrityError:
                messagebox.showerror("خطأ", "كود الصنف موجود بالفعل")
            except ValueError:
                messagebox.showerror("خطأ", "الرصيد والسعر يجب أن يكونا أرقاماً")

        modal.add_button("حفظ", save)

    def edit_item(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("تنبيه", "اختر صنفاً أولاً")
            return
        values = self.tree.item(sel[0])["values"]
        modal = Modal(self, "تعديل الصنف", 460, 500)
        fields = {}
        for i, (lbl, key) in enumerate([("كود الصنف", "code"), ("اسم الصنف", "name"),
                                        ("الوحدة", "unit"), ("الرصيد", "balance"), ("السعر", "price")]):
            fields[key] = modal.add_field(lbl, required=True)
            fields[key].insert(0, str(values[i]))
        fields["code"].configure(state="disabled")

        def update():
            try:
                name = fields["name"].get().strip()
                unit = fields["unit"].get().strip()
                bal = float(fields["balance"].get())
                price = float(fields["price"].get())
                if not name or not unit:
                    raise ValueError
                conn = db_connect()
                cur = conn.cursor()
                cur.execute("UPDATE items SET name=?, unit=?, balance=?, price=? WHERE code=?",
                            (name, unit, bal, price, values[0]))
                conn.commit()
                conn.close()
                modal.destroy()
                self.load_data()
                messagebox.showinfo("تم", "تم تحديث الصنف")
            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال قيم صحيحة")

        modal.add_button("تحديث", update, color=COLORS["primary"])

    def delete_item(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("تنبيه", "اختر صنفاً أولاً")
            return
        code = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("تأكيد", f"هل تريد حذف الصنف {code}؟"):
            conn = db_connect()
            cur = conn.cursor()
            cur.execute("DELETE FROM items WHERE code=?", (code,))
            conn.commit()
            conn.close()
            self.load_data()
            messagebox.showinfo("تم", "تم حذف الصنف")