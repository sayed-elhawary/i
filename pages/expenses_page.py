# pages/expenses_page.py
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta
from config import COLORS, FONT
from widgets import (
    create_header, card, label, entry, button, build_tree,
    clear_tree, FilterMixin, ScrollFrame, Modal
)
from database import get_expenses, add_expense, delete_expense, get_expense_total


class ExpensesPage(tk.Frame, FilterMixin):
    ACCENT = "#C45A7A"  # لون وردي

    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller

        create_header(self, "💰 المصروفات", controller.show_dashboard,
                      subtitle="تسجيل وإدارة المصروفات اليومية", accent=self.ACCENT)

        scroll = ScrollFrame(self)
        scroll.pack(fill="both", expand=True, padx=15, pady=10)
        inner = scroll.inner

        # فلتر التاريخ
        self.setup_filter(inner, accent=self.ACCENT)

        # إجمالي المصروفات
        self._build_summary(inner)

        # جدول المصروفات
        self._build_table(inner)

        # أزرار الإجراءات
        self._build_buttons(inner)

        self.load_expenses()

    def _build_summary(self, parent):
        """عرض إجمالي المصروفات"""
        summary_frame = tk.Frame(parent, bg=COLORS["bg"])
        summary_frame.pack(fill="x", pady=(0, 10))

        self.total_label = label(
            summary_frame,
            text="إجمالي المصروفات: 0.00",
            size=16,
            bold=True,
            fg=self.ACCENT,
            bg=COLORS["bg"]
        )
        self.total_label.pack(anchor="e")

    def _build_table(self, parent):
        """جدول عرض المصروفات"""
        c = card(parent)
        c.pack(fill="both", expand=True)

        columns = ("id", "name", "quantity", "price", "total", "expense_date", "note")
        headings = {
            "id": "#",
            "name": "الاسم",
            "quantity": "العدد",
            "price": "السعر",
            "total": "الإجمالي",
            "expense_date": "التاريخ",
            "note": "ملاحظات"
        }
        widths = {
            "id": 60,
            "name": 200,
            "quantity": 80,
            "price": 100,
            "total": 120,
            "expense_date": 130,
            "note": 250
        }

        table_wrap, self.tree = build_tree(c, columns, headings, widths, style="Big.Treeview", height=12)
        table_wrap.pack(fill="both", expand=True, padx=12, pady=12)

    def _build_buttons(self, parent):
        """أزرار التحكم"""
        btn_frame = tk.Frame(parent, bg=COLORS["bg"])
        btn_frame.pack(fill="x", pady=(10, 0))

        button(
            btn_frame, "➕ إضافة مصروف",
            self.add_expense,
            bg=self.ACCENT,
            size=11, padx=12, pady=6
        ).pack(side="right", padx=4)

        button(
            btn_frame, "🗑️ حذف",
            self.delete_expense,
            bg=COLORS["danger"],
            size=11, padx=12, pady=6
        ).pack(side="right", padx=4)

    def load_expenses(self, from_date=None, to_date=None):
        """تحميل المصروفات من قاعدة البيانات"""
        clear_tree(self.tree)

        rows = get_expenses(from_date, to_date)

        total = 0.0
        for i, row in enumerate(rows):
            # row = (id, name, quantity, price, total, expense_date, note, created_at)
            tag = "odd" if i % 2 else "even"
            self.tree.insert(
                "", "end",
                values=(
                    row[0], row[1],
                    f"{row[2]:.2f}" if row[2] else "1.00",
                    f"{row[3]:.2f}",
                    f"{row[4]:.2f}",
                    row[5],
                    row[6] or ""
                ),
                tags=(tag,)
            )
            total += row[4]

        # تحديث الإجمالي
        self.total_label.configure(text=f"إجمالي المصروفات: {total:,.2f}")

    def add_expense(self):
        """إضافة مصروف جديد"""
        modal = Modal(self, "إضافة مصروف جديد", 460, 520)

        name_entry = modal.add_field("اسم المصروف *", required=True)
        qty_entry = modal.add_field("العدد", required=False)
        qty_entry.insert(0, "1")

        price_entry = modal.add_field("السعر *", required=True)
        date_entry = modal.add_field("التاريخ", required=False)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        note_entry = modal.add_field("ملاحظات", required=False)

        # حساب الإجمالي تلقائياً عند تغيير العدد أو السعر
        def update_total(*args):
            try:
                qty = float(qty_entry.get().strip() or 1)
                price = float(price_entry.get().strip() or 0)
                total = qty * price
                # نعرض الإجمالي في مكان ما
                # يمكن إضافة label لعرض الإجمالي
            except ValueError:
                pass

        qty_entry.bind("<KeyRelease>", update_total)
        price_entry.bind("<KeyRelease>", update_total)

        def save():
            name = name_entry.get().strip()
            if not name:
                messagebox.showerror("خطأ", "اسم المصروف مطلوب")
                return

            try:
                qty = float(qty_entry.get().strip() or 1)
                if qty <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("خطأ", "العدد يجب أن يكون رقماً موجباً")
                return

            try:
                price = float(price_entry.get().strip() or 0)
                if price <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("خطأ", "السعر يجب أن يكون رقماً موجباً")
                return

            expense_date = date_entry.get().strip()
            if not expense_date:
                expense_date = datetime.now().strftime("%Y-%m-%d")

            note = note_entry.get().strip()

            total = qty * price

            try:
                add_expense(name, qty, price, total, expense_date, note)
                modal.destroy()
                self.load_expenses()
                messagebox.showinfo("تم", "تم إضافة المصروف بنجاح")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ أثناء الحفظ:\n{e}")

        modal.add_button("حفظ", save, color=self.ACCENT)

    def delete_expense(self):
        """حذف المصروف المحدد"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("تنبيه", "اختر مصروفاً أولاً")
            return

        expense_id = int(self.tree.item(sel[0])["values"][0])
        name = self.tree.item(sel[0])["values"][1]

        if messagebox.askyesno("تأكيد", f"هل تريد حذف المصروف '{name}'؟"):
            delete_expense(expense_id)
            self.load_expenses()
            messagebox.showinfo("تم", "تم حذف المصروف")

    def apply_filter(self):
        """تطبيق فلتر التاريخ"""
        from_d, to_d = self.get_filter_dates()
        if from_d is None and to_d is None:
            return
        self.load_expenses(from_d, to_d)

    def clear_filter(self):
        """مسح الفلتر"""
        self.from_date.delete(0, "end")
        self.from_date.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
        self.to_date.delete(0, "end")
        self.to_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.load_expenses()

    def on_show(self):
        """تحديث عند عرض الصفحة"""
        self.load_expenses()