# pages/customer_account_page.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from config import COLORS, FONT
from widgets import create_header, button, card, label, entry, build_tree, clear_tree
from database import db_connect, get_customer_returns
import sqlite3


class CustomerAccountPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.current_customer = None
        self.customer_data = {}

        create_header(self, "📊 كشف حساب العملاء", controller.show_dashboard)

        content = tk.Frame(self, bg=COLORS["bg"])
        content.pack(expand=True, fill="both", padx=20, pady=15)

        # إطار اختيار العميل
        customer_frame = card(content)
        customer_frame.pack(fill="x", pady=(0, 10))

        inner = tk.Frame(customer_frame, bg="white")
        inner.pack(fill="x", padx=16, pady=10)

        tk.Label(inner, text="اختر العميل:", font=(FONT, 12, "bold"),
                bg="white", fg=COLORS["text"]).pack(side="right", padx=(0, 10))

        self.customer_var = tk.StringVar()
        self.customer_combo = ttk.Combobox(inner, textvariable=self.customer_var,
                                          font=(FONT, 11), width=45, state="readonly")
        self.customer_combo.pack(side="right", padx=(0, 15))
        self.customer_combo.bind("<<ComboboxSelected>>", self.on_customer_selected)

        btn_refresh = tk.Button(inner, text="🔄 تحديث", command=self.load_customers,
                               font=(FONT, 10, "bold"), bg=COLORS["primary"],
                               fg="white", relief="flat", bd=0, cursor="hand2",
                               padx=15, pady=5)
        btn_refresh.pack(side="right")

        # معلومات العميل
        self.info_frame = tk.Frame(content, bg=COLORS["bg"])
        self.info_frame.pack(fill="x", pady=(0, 10))

        self.customer_info = tk.Label(self.info_frame, text="الرجاء اختيار عميل لعرض كشف الحساب",
                                     font=(FONT, 12), bg=COLORS["bg"], fg=COLORS["text_muted"])
        self.customer_info.pack(anchor="e")

        # أزرار التحكم
        btn_frame = tk.Frame(content, bg=COLORS["bg"])
        btn_frame.pack(fill="x", pady=(0, 10))

        btn_pay = tk.Button(btn_frame, text="💰 تسديد", command=self.make_payment,
                           font=(FONT, 11, "bold"), bg=COLORS["success"],
                           fg="white", relief="flat", bd=0, cursor="hand2",
                           padx=15, pady=6)
        btn_pay.pack(side="right", padx=5)

        btn_export = tk.Button(btn_frame, text="📥 تصدير", command=self.export_statement,
                              font=(FONT, 11, "bold"), bg=COLORS["warning"],
                              fg="white", relief="flat", bd=0, cursor="hand2",
                              padx=15, pady=6)
        btn_export.pack(side="right", padx=5)

        btn_refresh2 = tk.Button(btn_frame, text="🔄 تحديث", command=self.load_statement,
                                font=(FONT, 11, "bold"), bg=COLORS["primary"],
                                fg="white", relief="flat", bd=0, cursor="hand2",
                                padx=15, pady=6)
        btn_refresh2.pack(side="right", padx=5)

        # الجدول الرئيسي
        table_card = card(content)
        table_card.pack(expand=True, fill="both")

        columns = ("date", "type", "item_name", "quantity", "price", "debit", "credit", "balance")
        headings = {
            "date": "التاريخ",
            "type": "نوع الحركة",
            "item_name": "البيان",
            "quantity": "الكمية",
            "price": "السعر",
            "debit": "مدين",
            "credit": "دائن",
            "balance": "الرصيد"
        }
        widths = {"date": 140, "type": 100, "item_name": 180, "quantity": 80, "price": 80, "debit": 100, "credit": 100, "balance": 120}

        table_wrap, self.tree = build_tree(table_card, columns, headings, widths)
        table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        # إحصائيات
        self.stats_label = tk.Label(content, text="", font=(FONT, 11),
                                   bg=COLORS["bg"], fg=COLORS["text_muted"])
        self.stats_label.pack(anchor="e", pady=(10, 0))

        # تحميل البيانات
        self.load_customers()

    def load_customers(self):
        """تحميل قائمة العملاء في الكومبو"""
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("SELECT code, name, balance FROM customers ORDER BY name")
        customers = cur.fetchall()
        conn.close()

        values = []
        self.customer_data = {}
        for c in customers:
            display = f"{c[1]} - كود: {c[0]} (رصيد: {c[2]:,.2f})"
            values.append(display)
            self.customer_data[display] = c[0]

        self.customer_combo['values'] = values

        if customers:
            self.customer_combo.set("")
            self.current_customer = None
            self.clear_statement()

    def on_customer_selected(self, event):
        """عند اختيار عميل"""
        selection = self.customer_var.get()
        if selection and selection in self.customer_data:
            self.current_customer = self.customer_data[selection]
            self.load_statement()

    def load_statement(self):
        """تحميل كشف حساب العميل (مع المرتجعات)"""
        if not self.current_customer:
            return

        clear_tree(self.tree)

        conn = db_connect()
        cur = conn.cursor()

        # جلب معلومات العميل
        cur.execute("SELECT name, phone, address, balance FROM customers WHERE code=?", (self.current_customer,))
        customer_info = cur.fetchone()
        if customer_info:
            name, phone, address, balance = customer_info
            self.customer_info.config(
                text=f"👤 {name} | 📞 {phone or 'لا يوجد'} | 🏠 {address or 'لا يوجد'} | 💰 الرصيد الحالي: {balance:,.2f} جنيه",
                fg=COLORS["danger"] if balance > 0 else COLORS["success_dark"]
            )

        # جلب معاملات البيع الآجل
        cur.execute("""
            SELECT 
                date as date,
                'بيع' as type,
                item_name,
                quantity,
                price,
                total as debit,
                0 as credit,
                created_at as sort_date,
                '' as reason
            FROM transactions
            WHERE customer_code = ? AND transaction_type = 'صرف' AND sale_type = 'آجل'
            ORDER BY created_at
        """, (self.current_customer,))
        sales = cur.fetchall()

        # جلب التسديدات
        cur.execute("""
            SELECT 
                payment_date as date,
                'تسديد' as type,
                note as item_name,
                0 as quantity,
                0 as price,
                0 as debit,
                amount as credit,
                created_at as sort_date,
                '' as reason
            FROM customer_payments
            WHERE customer_code = ?
            ORDER BY created_at
        """, (self.current_customer,))
        payments = cur.fetchall()

        conn.close()

        # جلب مرتجعات العميل (من الدالة الجديدة)
        customer_returns = get_customer_returns(self.current_customer)

        # تحويل مرتجعات العميل إلى نفس التنسيق
        returns_formatted = []
        for r in customer_returns:
            # r = (date, type, item_name, quantity, price, debit, credit, sort_date, reason)
            date, trans_type, item_name, qty, price, debit, credit, sort_date, reason = r
            returns_formatted.append((date, trans_type, item_name, qty, price, debit, credit, sort_date, reason))

        # دمج الكل
        transactions = list(sales) + list(payments) + returns_formatted
        transactions.sort(key=lambda x: x[7])  # ترتيب حسب sort_date

        # حساب الرصيد التراكمي
        running_balance = 0
        total_sales = 0
        total_payments = 0
        total_returns = 0

        for i, trans in enumerate(transactions):
            date, trans_type, item_name, qty, price, debit, credit, sort_date, reason = trans

            if trans_type == "بيع":
                running_balance += debit
                total_sales += debit
            elif trans_type == "مرتجع صرف":
                # المرتجع يقلل من رصيد العميل (دائن)
                running_balance -= credit
                total_returns += credit
            else:  # تسديد
                running_balance -= credit
                total_payments += credit

            # عرض السبب في البيان إذا وجد
            display_name = item_name or "-"
            if reason and trans_type in ["مرتجع صرف", "تسديد"]:
                display_name = f"{display_name} ({reason})"

            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=(
                date[:10] if date else "-",
                trans_type,
                display_name,
                f"{qty:,.2f}" if qty else "-",
                f"{price:,.2f}" if price else "-",
                f"{debit:,.2f}" if debit else "-",
                f"{credit:,.2f}" if credit else "-",
                f"{running_balance:,.2f}"
            ), tags=(tag,))

        # تحديث الإحصائيات
        stats = f"📊 إجمالي المبيعات الآجلة: {total_sales:,.2f} | إجمالي المرتجعات: {total_returns:,.2f} | إجمالي التسديدات: {total_payments:,.2f} | الرصيد المتبقي: {running_balance:,.2f}"
        self.stats_label.config(text=stats)

    def clear_statement(self):
        """مسح الجدول"""
        clear_tree(self.tree)
        self.customer_info.config(text="الرجاء اختيار عميل لعرض كشف الحساب", fg=COLORS["text_muted"])
        self.stats_label.config(text="")

    def make_payment(self):
        """تسديد دفعة من العميل"""
        if not self.current_customer:
            messagebox.showwarning("تنبيه", "اختر عميلاً أولاً")
            return

        conn = db_connect()
        cur = conn.cursor()
        cur.execute("SELECT name, balance FROM customers WHERE code=?", (self.current_customer,))
        customer = cur.fetchone()
        conn.close()

        if not customer:
            messagebox.showerror("خطأ", "العميل غير موجود")
            return

        # نافذة تسديد
        payment_window = tk.Toplevel(self)
        payment_window.title(f"تسديد من العميل: {customer[0]}")
        payment_window.geometry("450x350")
        payment_window.configure(bg=COLORS["bg"])
        payment_window.transient(self)
        payment_window.grab_set()

        payment_window.update_idletasks()
        w, h = 450, 350
        x = (payment_window.winfo_screenwidth() - w) // 2
        y = (payment_window.winfo_screenheight() - h) // 2
        payment_window.geometry(f"{w}x{h}+{x}+{y}")

        main_frame = tk.Frame(payment_window, bg=COLORS["bg"])
        main_frame.pack(expand=True, fill="both", padx=20, pady=20)

        tk.Label(main_frame, text=f"تسديد من العميل: {customer[0]}", 
                font=(FONT, 16, "bold"), bg=COLORS["bg"], fg=COLORS["primary"]).pack(pady=(0, 15))

        tk.Label(main_frame, text=f"الرصيد الحالي: {customer[1]:,.2f} جنيه",
                font=(FONT, 12, "bold"), bg=COLORS["bg"], fg=COLORS["danger"] if customer[1] > 0 else COLORS["success"]).pack(pady=(0, 15))

        amount_frame = tk.Frame(main_frame, bg=COLORS["bg"])
        amount_frame.pack(fill="x", pady=5)
        tk.Label(amount_frame, text="المبلغ المدفوع:", font=(FONT, 12),
                bg=COLORS["bg"], fg=COLORS["text"]).pack(side="right", padx=(0, 10))
        amount_entry = tk.Entry(amount_frame, font=(FONT, 12), width=20)
        amount_entry.pack(side="right")

        note_frame = tk.Frame(main_frame, bg=COLORS["bg"])
        note_frame.pack(fill="x", pady=5)
        tk.Label(note_frame, text="ملاحظة:", font=(FONT, 12),
                bg=COLORS["bg"], fg=COLORS["text"]).pack(side="right", padx=(0, 10))
        note_entry = tk.Entry(note_frame, font=(FONT, 12), width=20)
        note_entry.pack(side="right")

        def save_payment():
            try:
                amt = float(amount_entry.get().strip())
                if amt <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("خطأ", "المبلغ يجب أن يكون رقماً أكبر من صفر")
                return

            if amt > customer[1]:
                if not messagebox.askyesno("تأكيد", f"المبلغ المدخل ({amt:,.2f}) أكبر من الرصيد المستحق ({customer[1]:,.2f})\nهل تريد المتابعة؟"):
                    return

            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            note_text = note_entry.get().strip() or "تسديد"

            try:
                conn = db_connect()
                cur = conn.cursor()

                new_balance = customer[1] - amt
                cur.execute("UPDATE customers SET balance=? WHERE code=?", (new_balance, self.current_customer))

                cur.execute("""
                    INSERT INTO customer_payments (customer_code, customer_name, amount, payment_date, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (self.current_customer, customer[0], amt, now, note_text, now))

                conn.commit()
                conn.close()

                payment_window.destroy()
                self.load_customers()
                self.load_statement()
                messagebox.showinfo("تم", f"✅ تم تسديد {amt:,.2f} جنيه بنجاح")

            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg=COLORS["bg"])
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="تسديد", command=save_payment,
                 font=(FONT, 12, "bold"), bg=COLORS["success"],
                 fg="white", relief="flat", bd=0, cursor="hand2",
                 padx=25, pady=8).pack(side="right", padx=5)

        tk.Button(btn_frame, text="إلغاء", command=payment_window.destroy,
                 font=(FONT, 12, "bold"), bg=COLORS["danger"],
                 fg="white", relief="flat", bd=0, cursor="hand2",
                 padx=25, pady=8).pack(side="right", padx=5)

    def export_statement(self):
        """تصدير كشف الحساب"""
        if not self.current_customer:
            messagebox.showwarning("تنبيه", "اختر عميلاً أولاً")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")],
            title="حفظ كشف حساب العميل"
        )

        if not file_path:
            return

        try:
            conn = db_connect()
            cur = conn.cursor()
            cur.execute("SELECT name, phone, address FROM customers WHERE code=?", (self.current_customer,))
            customer = cur.fetchone()
            conn.close()

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"{'='*80}\n")
                f.write(f"كشف حساب العميل\n")
                f.write(f"العميل: {customer[0]}\n")
                f.write(f"الهاتف: {customer[1] or 'لا يوجد'}\n")
                f.write(f"العنوان: {customer[2] or 'لا يوجد'}\n")
                f.write(f"التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*80}\n\n")

                f.write(f"{'التاريخ':<15} {'النوع':<12} {'البيان':<25} {'الكمية':<10} {'السعر':<10} {'مدين':<12} {'دائن':<12} {'الرصيد':<12}\n")
                f.write(f"{'-'*80}\n")

                total_sales = total_payments = total_returns = 0
                for item in self.tree.get_children():
                    values = self.tree.item(item)["values"]
                    f.write(f"{values[0]:<15} {values[1]:<12} {values[2]:<25} {values[3]:<10} {values[4]:<10} {values[5]:<12} {values[6]:<12} {values[7]:<12}\n")
                    if values[1] == "بيع":
                        total_sales += float(values[5].replace(",", ""))
                    elif values[1] == "مرتجع صرف":
                        total_returns += float(values[6].replace(",", ""))
                    else:
                        total_payments += float(values[6].replace(",", ""))

                f.write(f"\n{'='*80}\n")
                f.write(f"الإجماليات:\n")
                f.write(f"إجمالي المبيعات الآجلة: {total_sales:,.2f}\n")
                f.write(f"إجمالي المرتجعات: {total_returns:,.2f}\n")
                f.write(f"إجمالي التسديدات: {total_payments:,.2f}\n")
                f.write(f"الرصيد المتبقي: {total_sales - total_returns - total_payments:,.2f}\n")
                f.write(f"{'='*80}\n")

            messagebox.showinfo("نجاح", f"✅ تم تصدير كشف الحساب بنجاح إلى:\n{file_path}")

        except Exception as e:
            messagebox.showerror("خطأ", f"❌ حدث خطأ أثناء التصدير:\n{str(e)}")

    def on_show(self):
        """تحديث البيانات عند عرض الصفحة"""
        self.load_customers()
        if self.current_customer:
            self.load_statement()