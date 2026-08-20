# pages/returns_page.py
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta
from config import COLORS, FONT
from widgets import (
    create_header, card, label, entry, button, build_tree,
    clear_tree, FilterMixin, ScrollFrame, Modal
)
from database import (
    get_transaction_by_id, search_transactions_by_code,
    add_return, get_returns, delete_return
)


class ReturnsPage(tk.Frame, FilterMixin):
    ACCENT = "#2A7A7A"  # لون تيل

    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.current_transaction = None

        create_header(self, "↩ المرتجعات", controller.show_dashboard,
                      subtitle="إدارة مرتجعات أذونات الإضافة والصرف", accent=self.ACCENT)

        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True, padx=15, pady=10)
        inner = scroll.inner

        # فلتر التاريخ
        self.setup_filter(inner, accent=self.ACCENT)

        # قسم البحث عن معاملة
        self._build_search_section(inner)

        # تفاصيل المعاملة المختارة
        self._build_transaction_details(inner)

        # قسم إضافة مرتجع
        self._build_return_section(inner)

        # جدول المرتجعات
        self._build_returns_table(inner)

        self.load_returns()

    def _build_search_section(self, parent):
        """قسم البحث عن معاملة لإضافة مرتجع"""
        c = card(parent)
        c.pack(fill="x", pady=(0, 10))

        inner = tk.Frame(c, bg=COLORS["card"])
        inner.pack(fill="x", padx=16, pady=12)

        label(inner, "🔎 البحث عن معاملة", size=14, bold=True,
              bg=COLORS["card"]).pack(anchor="e", pady=(0, 8))

        # صف البحث
        row = tk.Frame(inner, bg=COLORS["card"])
        row.pack(fill="x")

        # نوع المعاملة
        label(row, "النوع:", size=11, fg=COLORS["text_muted"],
              bg=COLORS["card"]).pack(side="right", padx=(0, 8))

        self.transaction_type_var = tk.StringVar(value="كل")
        type_combo = ttk.Combobox(
            row, textvariable=self.transaction_type_var,
            values=["كل", "إضافة", "صرف"],
            width=12, font=(FONT, 11)
        )
        type_combo.pack(side="right", padx=(0, 10))

        # حقل البحث - نستخدم tk.Entry مباشرة مع placeholder يدوي
        self.search_var = tk.StringVar()
        self._search_job = None
        self.search_var.trace_add("write", self._schedule_search)

        # إنشاء إطار لحقل البحث مع placeholder
        search_frame = tk.Frame(row, bg=COLORS["card"])
        search_frame.pack(side="right", fill="x", expand=True)

        # ننشئ Entry يدوياً مع placeholder
        self.search_entry = tk.Entry(
            search_frame,
            textvariable=self.search_var,
            font=(FONT, 12),
            justify="right",
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["primary"],
            bg="white",
            fg=COLORS["text"],
            insertbackground=COLORS["text"]
        )
        self.search_entry.pack(side="right", fill="x", ipady=4)

        # إضافة placeholder
        self._search_placeholder = "اكتب كود أو اسم الصنف"
        self._search_has_placeholder = True
        self.search_entry.insert(0, self._search_placeholder)
        self.search_entry.configure(fg=COLORS["text_muted"])

        def on_focus_in(e):
            if self._search_has_placeholder:
                self.search_entry.delete(0, "end")
                self.search_entry.configure(fg=COLORS["text"])
                self._search_has_placeholder = False

        def on_focus_out(e):
            if not self.search_var.get().strip():
                self.search_entry.insert(0, self._search_placeholder)
                self.search_entry.configure(fg=COLORS["text_muted"])
                self._search_has_placeholder = True

        self.search_entry.bind("<FocusIn>", on_focus_in)
        self.search_entry.bind("<FocusOut>", on_focus_out)

        label(row, "بحث:", size=11, fg=COLORS["text_muted"],
              bg=COLORS["card"]).pack(side="right", padx=(0, 8))

        # نتائج البحث
        self.results_frame = tk.Frame(inner, bg=COLORS["card"])
        self.results_frame.pack(fill="x", pady=(8, 0))

    def _build_transaction_details(self, parent):
        """عرض تفاصيل المعاملة المختارة"""
        c = card(parent)
        c.pack(fill="x", pady=(0, 10))

        inner = tk.Frame(c, bg=COLORS["card"])
        inner.pack(fill="x", padx=16, pady=12)

        label(inner, "📋 تفاصيل المعاملة", size=14, bold=True,
              bg=COLORS["card"]).pack(anchor="e", pady=(0, 8))

        details_frame = tk.Frame(inner, bg=COLORS["row_alt"],
                                 highlightbackground=COLORS["border"],
                                 highlightthickness=1)
        details_frame.pack(fill="x", pady=5)

        self.details_label = tk.Label(
            details_frame,
            text="لم يتم اختيار معاملة بعد",
            font=(FONT, 12),
            bg=COLORS["row_alt"],
            fg=COLORS["text_muted"],
            anchor="e",
            justify="right",
            padx=12,
            pady=10
        )
        self.details_label.pack(fill="x")

    def _build_return_section(self, parent):
        """قسم إضافة المرتجع"""
        c = card(parent)
        c.pack(fill="x", pady=(0, 10))

        inner = tk.Frame(c, bg=COLORS["card"])
        inner.pack(fill="x", padx=16, pady=12)

        label(inner, "🔄 إضافة مرتجع", size=14, bold=True,
              bg=COLORS["card"]).pack(anchor="e", pady=(0, 8))

        row = tk.Frame(inner, bg=COLORS["card"])
        row.pack(fill="x", pady=5)

        # الكمية المرتجعة
        label(row, "الكمية المرتجعة:", size=11, fg=COLORS["text_soft"],
              bg=COLORS["card"]).pack(side="right", padx=(0, 8))

        self.return_qty_entry = entry(row, width=12, size=12)
        self.return_qty_entry.pack(side="right", padx=(0, 15), ipady=4)

        # سبب المرتجع
        label(row, "السبب:", size=11, fg=COLORS["text_soft"],
              bg=COLORS["card"]).pack(side="right", padx=(0, 8))

        self.reason_entry = entry(row, width=25)
        self.reason_entry.pack(side="right", ipady=4)

        # زر حفظ المرتجع
        button(inner, "💾 حفظ المرتجع", self.save_return,
               bg=self.ACCENT, size=12, padx=16, pady=8
               ).pack(anchor="e", pady=(10, 0))

    def _build_returns_table(self, parent):
        """جدول المرتجعات"""
        c = card(parent)
        c.pack(fill="both", expand=True)

        columns = ("id", "trans_id", "type", "item_code", "item_name",
                   "quantity", "price", "total", "return_date", "reason")
        headings = {
            "id": "#",
            "trans_id": "رقم الفاتورة",
            "type": "نوع المرتجع",
            "item_code": "كود الصنف",
            "item_name": "اسم الصنف",
            "quantity": "الكمية",
            "price": "السعر",
            "total": "الإجمالي",
            "return_date": "تاريخ المرتجع",
            "reason": "السبب"
        }
        widths = {
            "id": 50,
            "trans_id": 80,
            "type": 70,
            "item_code": 90,
            "item_name": 160,
            "quantity": 80,
            "price": 80,
            "total": 100,
            "return_date": 120,
            "reason": 200
        }

        table_wrap, self.tree = build_tree(c, columns, headings, widths,
                                           style="Big.Treeview", height=8)
        table_wrap.pack(fill="both", expand=True, padx=12, pady=12)

        # إضافة تنسيق للألوان
        self.tree.tag_configure("return_in", foreground=COLORS["danger_dark"])
        self.tree.tag_configure("return_out", foreground=COLORS["success_dark"])

        # زر حذف المرتجع
        btn_frame = tk.Frame(c, bg=COLORS["card"])
        btn_frame.pack(fill="x", padx=12, pady=(0, 12))

        button(btn_frame, "🗑️ حذف مرتجع", self.delete_return,
               bg=COLORS["danger"], size=10, padx=12, pady=6
               ).pack(side="right")

    def _schedule_search(self, *_):
        """جدولة البحث بعد تأخير"""
        # إذا كان placeholder نشطاً، لا تبحث
        if self._search_has_placeholder:
            return
        if self._search_job:
            try:
                self.after_cancel(self._search_job)
            except Exception:
                pass
        self._search_job = self.after(300, self.do_search)

    def do_search(self):
        """تنفيذ البحث عن المعاملات"""
        text = self.search_var.get().strip()
        if self._search_has_placeholder or not text:
            return

        trans_type = self.transaction_type_var.get()
        if trans_type == "كل":
            trans_type = None

        # تنظيف نتائج البحث السابقة
        for widget in self.results_frame.winfo_children():
            widget.destroy()

        rows = search_transactions_by_code(text, trans_type, limit=15)

        if not rows:
            tk.Label(
                self.results_frame,
                text="لا توجد معاملات مطابقة",
                font=(FONT, 10),
                fg=COLORS["text_muted"],
                bg=COLORS["card"],
                anchor="e"
            ).pack(fill="x", pady=5)
            return

        # عرض النتائج كأزرار
        for row in rows:
            # row = (id, item_code, item_name, transaction_type, quantity,
            #        price, date, source, receiver, supplier_name, customer_name)
            trans_id, code, name, ttype, qty, price, date, source, receiver, sup, cust = row

            # تحديد الطرف
            party = ""
            if ttype == "إضافة" and sup:
                party = f"المورد: {sup}"
            elif ttype == "صرف" and cust:
                party = f"العميل: {cust}"
            elif receiver:
                party = f"المستلم: {receiver}"

            btn_text = f"#{trans_id} | {ttype} | {code} - {name} | الكمية: {qty:.2f} | السعر: {price:.2f} | {date[:10]}"
            if party:
                btn_text += f" | {party}"

            btn = tk.Button(
                self.results_frame,
                text=btn_text,
                command=lambda r=row: self.select_transaction(r),
                font=(FONT, 10),
                bg=COLORS["row_alt"],
                fg=COLORS["text"],
                activebackground=COLORS["primary_soft"],
                relief="flat",
                bd=0,
                cursor="hand2",
                anchor="e",
                justify="right",
                padx=10,
                pady=5
            )
            btn.pack(fill="x", pady=2)

    def select_transaction(self, row):
        """اختيار معاملة لعمل مرتجع"""
        self.current_transaction = row
        # row = (id, item_code, item_name, transaction_type, quantity,
        #        price, date, source, receiver, supplier_name, customer_name)

        trans_id, code, name, ttype, qty, price, date, source, receiver, sup, cust = row

        details = f"""
رقم الفاتورة: {trans_id}
نوع المعاملة: {ttype}
الصنف: {code} - {name}
الكمية: {qty:.2f}
السعر: {price:.2f}
التاريخ: {date[:10]}
        """
        if ttype == "إضافة" and sup:
            details += f"المورد: {sup}"
        elif ttype == "صرف" and cust:
            details += f"العميل: {cust}"
        elif receiver:
            details += f"المستلم: {receiver}"

        self.details_label.configure(
            text=details,
            fg=COLORS["text"],
            bg=COLORS["success_soft"]
        )

        # وضع الكمية الافتراضية
        self.return_qty_entry.delete(0, "end")
        self.return_qty_entry.insert(0, str(qty))

    def save_return(self):
        """حفظ المرتجع"""
        if not self.current_transaction:
            messagebox.showwarning("تنبيه", "اختر معاملة أولاً")
            return

        trans_id, code, name, ttype, qty, price, date, source, receiver, sup, cust = self.current_transaction

        try:
            return_qty = float(self.return_qty_entry.get().strip())
            if return_qty <= 0:
                raise ValueError
            if return_qty > qty:
                messagebox.showerror("خطأ", f"الكمية المرتجعة ({return_qty:.2f}) أكبر من الكمية الأصلية ({qty:.2f})")
                return
        except ValueError:
            messagebox.showerror("خطأ", "الكمية المرتجعة يجب أن تكون رقماً موجباً")
            return

        reason = self.reason_entry.get().strip() or "مرتجع"

        total = return_qty * price
        return_date = datetime.now().strftime("%Y-%m-%d")

        try:
            add_return(trans_id, ttype, code, name, return_qty, price, total, return_date, reason)
            messagebox.showinfo("تم", f"تم إضافة المرتجع بنجاح\nالكمية: {return_qty:.2f}")
            self.load_returns()
            self.current_transaction = None
            self.details_label.configure(
                text="لم يتم اختيار معاملة بعد",
                fg=COLORS["text_muted"],
                bg=COLORS["row_alt"]
            )
            self.return_qty_entry.delete(0, "end")
            self.reason_entry.delete(0, "end")
            self.search_var.set("")
            # إعادة تعيين placeholder
            self.search_entry.delete(0, "end")
            self.search_entry.insert(0, self._search_placeholder)
            self.search_entry.configure(fg=COLORS["text_muted"])
            self._search_has_placeholder = True
            # تنظيف نتائج البحث
            for widget in self.results_frame.winfo_children():
                widget.destroy()
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء حفظ المرتجع:\n{e}")

    def load_returns(self, from_date=None, to_date=None):
        """تحميل المرتجعات"""
        clear_tree(self.tree)

        rows = get_returns(from_date, to_date)
        # row = (id, original_transaction_id, original_transaction_type,
        #        item_code, item_name, quantity, price, total,
        #        return_date, reason, created_at)

        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            # تحديد لون حسب نوع المرتجع
            type_tag = "return_in" if row[2] == "إضافة" else "return_out"

            self.tree.insert(
                "", "end",
                values=(
                    row[0], row[1], row[2], row[3], row[4],
                    f"{row[5]:.2f}", f"{row[6]:.2f}", f"{row[7]:.2f}",
                    row[8], row[9] or ""
                ),
                tags=(tag, type_tag)
            )

    def delete_return(self):
        """حذف مرتجع"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("تنبيه", "اختر مرتجعاً أولاً")
            return

        return_id = int(self.tree.item(sel[0])["values"][0])
        item_name = self.tree.item(sel[0])["values"][4]
        qty = float(self.tree.item(sel[0])["values"][5])

        if messagebox.askyesno("تأكيد", f"هل تريد حذف المرتجع للصنف '{item_name}'؟\nالكمية: {qty:.2f}"):
            delete_return(return_id)
            self.load_returns()
            messagebox.showinfo("تم", "تم حذف المرتجع")

    def apply_filter(self):
        """تطبيق فلتر التاريخ"""
        from_d, to_d = self.get_filter_dates()
        if from_d is None and to_d is None:
            return
        self.load_returns(from_d, to_d)

    def clear_filter(self):
        """مسح الفلتر"""
        self.from_date.delete(0, "end")
        self.from_date.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
        self.to_date.delete(0, "end")
        self.to_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.load_returns()

    def on_show(self):
        """تحديث عند عرض الصفحة"""
        self.load_returns()