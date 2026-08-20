# pages/report_page.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
from config import COLORS, FONT
from widgets import create_header, card, label, button, build_tree, clear_tree
from database import db_connect
import sqlite3


class ReportPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller

        create_header(self, "💰 التقرير المالي", controller.show_dashboard,
                      subtitle="عرض ملخص الحركات المالية بالتفصيل بما فيها المرتجعات")

        content = tk.Frame(self, bg=COLORS["bg"])
        content.pack(expand=True, fill="both", padx=20, pady=15)

        # إطار الفلترة
        filter_frame = card(content)
        filter_frame.pack(fill="x", pady=(0, 10))

        filter_inner = tk.Frame(filter_frame, bg="white")
        filter_inner.pack(fill="x", padx=16, pady=10)

        # تاريخ من
        tk.Label(filter_inner, text="من تاريخ:", font=(FONT, 11),
                bg="white", fg=COLORS["text"]).pack(side="right", padx=(0, 5))
        self.from_date = tk.Entry(filter_inner, font=(FONT, 11), width=12)
        self.from_date.pack(side="right", padx=(0, 15))
        self.from_date.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))

        # تاريخ إلى
        tk.Label(filter_inner, text="إلى تاريخ:", font=(FONT, 11),
                bg="white", fg=COLORS["text"]).pack(side="right", padx=(0, 5))
        self.to_date = tk.Entry(filter_inner, font=(FONT, 11), width=12)
        self.to_date.pack(side="right", padx=(0, 15))
        self.to_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        # أزرار
        btn_refresh = tk.Button(filter_inner, text="🔄 عرض", command=self.load_report,
                               font=(FONT, 10, "bold"), bg=COLORS["primary"],
                               fg="white", relief="flat", bd=0, cursor="hand2",
                               padx=15, pady=5)
        btn_refresh.pack(side="right", padx=5)

        btn_export = tk.Button(filter_inner, text="📥 تصدير", command=self.export_report,
                              font=(FONT, 10, "bold"), bg=COLORS["warning"],
                              fg="white", relief="flat", bd=0, cursor="hand2",
                              padx=15, pady=5)
        btn_export.pack(side="right", padx=5)

        # إطار الملخص
        summary_frame = tk.Frame(content, bg=COLORS["bg"])
        summary_frame.pack(fill="x", pady=(0, 10))

        # بطاقات الإحصائيات (10 بطاقات - إضافة المرتجعات)
        self.stats_cards = {}
        stats_data = [
            ("total_purchases", "💰 إجمالي المشتريات", "0.00", COLORS["success"]),
            ("total_sales", "💵 إجمالي المبيعات", "0.00", COLORS["primary"]),
            ("total_cash_sales", "💳 مبيعات نقدية", "0.00", COLORS["teal"]),
            ("total_credit_sales", "📋 مبيعات آجلة", "0.00", COLORS["warning"]),
            ("total_customer_payments", "💵 تسديدات عملاء", "0.00", "#059669"),
            ("total_supplier_payments", "💰 تسديدات موردين", "0.00", "#dc2626"),
            ("net_cash", "💵 صافي النقدية", "0.00", COLORS["purple"]),
            ("net_profit", "📈 صافي الربح", "0.00", COLORS["gold"]),
            ("total_returns_in", "↩ مرتجعات موردين (إضافة)", "0.00", "#8B0000"),
            ("total_returns_out", "↩ مرتجعات عملاء (صرف)", "0.00", "#006400"),
        ]

        # ترتيب البطاقات في صفين (5 لكل صف)
        for i, (key, title, default, color) in enumerate(stats_data):
            card_frame = tk.Frame(summary_frame, bg="white", 
                                 highlightbackground=COLORS["border"],
                                 highlightthickness=1)
            row = i // 5
            col = i % 5
            card_frame.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

            tk.Label(card_frame, text=title, font=(FONT, 10),
                    bg="white", fg=COLORS["text_soft"]).pack(anchor="e", padx=8, pady=(6, 2))

            self.stats_cards[key] = tk.Label(card_frame, text=default, 
                                            font=(FONT, 14, "bold"),
                                            bg="white", fg=color)
            self.stats_cards[key].pack(anchor="e", padx=8, pady=(0, 6))

        for c in range(5):
            summary_frame.grid_columnconfigure(c, weight=1)
        for r in range(2):
            summary_frame.grid_rowconfigure(r, weight=1)

        # تبويبات التقرير
        notebook = ttk.Notebook(content)
        notebook.pack(expand=True, fill="both", pady=(10, 0))

        # التبويب 1: تفاصيل الحركات
        details_frame = tk.Frame(notebook, bg=COLORS["bg"])
        notebook.add(details_frame, text="📋 تفاصيل الحركات")

        # إضافة عمود "نوع المرتجع" إن وجد
        detail_columns = ("date", "type", "item_name", "quantity", "price", "amount", "customer", "supplier", "sale_type", "return_type")
        detail_headings = {
            "date": "التاريخ",
            "type": "نوع الحركة",
            "item_name": "البيان",
            "quantity": "الكمية",
            "price": "السعر",
            "amount": "المبلغ",
            "customer": "العميل",
            "supplier": "المورد",
            "sale_type": "نوع البيع",
            "return_type": "نوع المرتجع"
        }
        detail_widths = {
            "date": 110,
            "type": 120,
            "item_name": 160,
            "quantity": 70,
            "price": 70,
            "amount": 110,
            "customer": 130,
            "supplier": 130,
            "sale_type": 70,
            "return_type": 90
        }

        detail_table_wrap, self.details_tree = build_tree(
            details_frame, detail_columns, detail_headings, detail_widths, style="Big.Treeview", height=12
        )
        detail_table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        # التبويب 2: ملخص الأصناف
        items_frame = tk.Frame(notebook, bg=COLORS["bg"])
        notebook.add(items_frame, text="📦 ملخص الأصناف")

        columns = ("code", "name", "unit", "purchased", "sold", "balance", "purchase_value", "sale_value", "profit")
        headings = {
            "code": "الكود",
            "name": "الصنف",
            "unit": "الوحدة",
            "purchased": "كمية مشتراه",
            "sold": "كمية مباعة",
            "balance": "الرصيد",
            "purchase_value": "قيمة الشراء",
            "sale_value": "قيمة البيع",
            "profit": "الربح/الخسارة"
        }
        widths = {
            "code": 80,
            "name": 180,
            "unit": 60,
            "purchased": 100,
            "sold": 100,
            "balance": 100,
            "purchase_value": 120,
            "sale_value": 120,
            "profit": 120
        }

        items_table_wrap, self.items_tree = build_tree(
            items_frame, columns, headings, widths, style="Big.Treeview", height=12
        )
        items_table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        # التبويب 3: تفاصيل العملاء (الآجل)
        customers_frame = tk.Frame(notebook, bg=COLORS["bg"])
        notebook.add(customers_frame, text="👤 تفاصيل العملاء (آجل)")

        cust_columns = ("code", "name", "phone", "total_sales", "total_paid", "balance")
        cust_headings = {
            "code": "الكود",
            "name": "الاسم",
            "phone": "الهاتف",
            "total_sales": "إجمالي المشتريات",
            "total_paid": "إجمالي المسدد",
            "balance": "الرصيد المتبقي"
        }
        cust_widths = {
            "code": 100,
            "name": 200,
            "phone": 150,
            "total_sales": 140,
            "total_paid": 140,
            "balance": 140
        }

        cust_table_wrap, self.customers_tree = build_tree(
            customers_frame, cust_columns, cust_headings, cust_widths, style="Big.Treeview", height=12
        )
        cust_table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        # التبويب 4: تفاصيل الموردين
        suppliers_frame = tk.Frame(notebook, bg=COLORS["bg"])
        notebook.add(suppliers_frame, text="🏢 تفاصيل الموردين")

        supp_columns = ("code", "name", "phone", "total_supplies", "total_paid", "balance")
        supp_headings = {
            "code": "الكود",
            "name": "الاسم",
            "phone": "الهاتف",
            "total_supplies": "إجمالي التوريدات",
            "total_paid": "إجمالي المسدد",
            "balance": "الرصيد المتبقي"
        }
        supp_widths = {
            "code": 100,
            "name": 200,
            "phone": 150,
            "total_supplies": 140,
            "total_paid": 140,
            "balance": 140
        }

        supp_table_wrap, self.suppliers_tree = build_tree(
            suppliers_frame, supp_columns, supp_headings, supp_widths, style="Big.Treeview", height=12
        )
        supp_table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        # التبويب 5: المرتجعات (جديد)
        returns_frame = tk.Frame(notebook, bg=COLORS["bg"])
        notebook.add(returns_frame, text="↩ المرتجعات")

        return_columns = ("id", "original_trans_id", "type", "item_code", "item_name", "quantity", "price", "total", "return_date", "reason")
        return_headings = {
            "id": "#",
            "original_trans_id": "رقم الفاتورة",
            "type": "نوع المرتجع",
            "item_code": "كود الصنف",
            "item_name": "اسم الصنف",
            "quantity": "الكمية",
            "price": "السعر",
            "total": "الإجمالي",
            "return_date": "تاريخ المرتجع",
            "reason": "السبب"
        }
        return_widths = {
            "id": 50,
            "original_trans_id": 80,
            "type": 100,
            "item_code": 90,
            "item_name": 160,
            "quantity": 80,
            "price": 80,
            "total": 100,
            "return_date": 120,
            "reason": 200
        }

        return_table_wrap, self.returns_tree = build_tree(
            returns_frame, return_columns, return_headings, return_widths, style="Big.Treeview", height=12
        )
        return_table_wrap.pack(fill="both", expand=True, padx=10, pady=10)

        # تحميل البيانات
        self.load_report()

    def load_report(self):
        """تحميل التقرير بالكامل"""
        from_date = self.from_date.get().strip()
        to_date = self.to_date.get().strip()

        if not from_date or not to_date:
            messagebox.showwarning("تنبيه", "يرجى إدخال تاريخ البداية والنهاية")
            return

        try:
            datetime.strptime(from_date, "%Y-%m-%d")
            datetime.strptime(to_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("خطأ", "صيغة التاريخ غير صحيحة. استخدم YYYY-MM-DD")
            return

        self.load_summary(from_date, to_date)
        self.load_details(from_date, to_date)
        self.load_items_summary(from_date, to_date)
        self.load_customers_summary(from_date, to_date)
        self.load_suppliers_summary(from_date, to_date)
        self.load_returns_summary(from_date, to_date)

    def load_summary(self, from_date, to_date):
        """تحميل الملخص المالي مع المرتجعات"""
        conn = db_connect()
        cur = conn.cursor()

        # إجمالي المشتريات (توريد)
        cur.execute("""
            SELECT COALESCE(SUM(total), 0) 
            FROM transactions 
            WHERE transaction_type = 'إضافة' 
            AND date(created_at) BETWEEN ? AND ?
        """, (from_date, to_date))
        total_purchases = cur.fetchone()[0]

        # إجمالي المبيعات (كل المبيعات)
        cur.execute("""
            SELECT COALESCE(SUM(total), 0) 
            FROM transactions 
            WHERE transaction_type = 'صرف' 
            AND date(created_at) BETWEEN ? AND ?
        """, (from_date, to_date))
        total_sales = cur.fetchone()[0]

        # المبيعات النقدية
        cur.execute("""
            SELECT COALESCE(SUM(total), 0) 
            FROM transactions 
            WHERE transaction_type = 'صرف' AND sale_type = 'نقدي'
            AND date(created_at) BETWEEN ? AND ?
        """, (from_date, to_date))
        total_cash_sales = cur.fetchone()[0]

        # المبيعات الآجلة
        cur.execute("""
            SELECT COALESCE(SUM(total), 0) 
            FROM transactions 
            WHERE transaction_type = 'صرف' AND sale_type = 'آجل'
            AND date(created_at) BETWEEN ? AND ?
        """, (from_date, to_date))
        total_credit_sales = cur.fetchone()[0]

        # تسديدات العملاء (نقدية واردة)
        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) 
            FROM customer_payments 
            WHERE date(payment_date) BETWEEN ? AND ?
        """, (from_date, to_date))
        total_customer_payments = cur.fetchone()[0]

        # تسديدات الموردين (نقدية صادرة)
        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) 
            FROM supplier_payments 
            WHERE date(payment_date) BETWEEN ? AND ?
        """, (from_date, to_date))
        total_supplier_payments = cur.fetchone()[0]

        # ============================================================
        # المرتجعات
        # ============================================================
        # مرتجعات الإضافة (من الموردين) - تعتبر مصروف/نقص في الرصيد
        cur.execute("""
            SELECT COALESCE(SUM(total), 0) 
            FROM returns 
            WHERE original_transaction_type = 'إضافة'
            AND return_date BETWEEN ? AND ?
        """, (from_date, to_date))
        total_returns_in = cur.fetchone()[0]

        # مرتجعات الصرف (من العملاء) - تعتبر إيراد/زيادة في الرصيد
        cur.execute("""
            SELECT COALESCE(SUM(total), 0) 
            FROM returns 
            WHERE original_transaction_type = 'صرف'
            AND return_date BETWEEN ? AND ?
        """, (from_date, to_date))
        total_returns_out = cur.fetchone()[0]

        conn.close()

        # صافي النقدية = (مبيعات نقدية + تسديدات عملاء + مرتجعات صرف) - (تسديدات موردين + مرتجعات إضافة)
        net_cash = (total_cash_sales + total_customer_payments + total_returns_out) - (total_supplier_payments + total_returns_in)

        # صافي الربح = (إجمالي المبيعات + مرتجعات صرف) - (إجمالي المشتريات + مرتجعات إضافة)
        net_profit = (total_sales + total_returns_out) - (total_purchases + total_returns_in)

        # تحديث البطاقات
        self.stats_cards["total_purchases"].config(text=f"{total_purchases:,.2f} جنيه")
        self.stats_cards["total_sales"].config(text=f"{total_sales:,.2f} جنيه")
        self.stats_cards["total_cash_sales"].config(text=f"{total_cash_sales:,.2f} جنيه")
        self.stats_cards["total_credit_sales"].config(text=f"{total_credit_sales:,.2f} جنيه")
        self.stats_cards["total_customer_payments"].config(text=f"{total_customer_payments:,.2f} جنيه")
        self.stats_cards["total_supplier_payments"].config(text=f"{total_supplier_payments:,.2f} جنيه")
        self.stats_cards["total_returns_in"].config(text=f"{total_returns_in:,.2f} جنيه")
        self.stats_cards["total_returns_out"].config(text=f"{total_returns_out:,.2f} جنيه")
        
        cash_color = COLORS["success"] if net_cash >= 0 else COLORS["danger"]
        cash_sign = "+" if net_cash >= 0 else ""
        self.stats_cards["net_cash"].config(
            text=f"{cash_sign}{net_cash:,.2f} جنيه",
            fg=cash_color
        )
        
        profit_color = COLORS["success"] if net_profit >= 0 else COLORS["danger"]
        profit_sign = "+" if net_profit >= 0 else ""
        self.stats_cards["net_profit"].config(
            text=f"{profit_sign}{net_profit:,.2f} جنيه",
            fg=profit_color
        )

    def load_details(self, from_date, to_date):
        """تحميل تفاصيل الحركات مع المرتجعات"""
        clear_tree(self.details_tree)

        conn = db_connect()
        cur = conn.cursor()

        # 1. المشتريات من الموردين
        cur.execute("""
            SELECT 
                created_at as date,
                'شراء من مورد' as type,
                item_name,
                quantity,
                purchase_price as price,
                total as amount,
                '' as customer,
                supplier_name as supplier,
                '' as sale_type,
                '' as return_type
            FROM transactions 
            WHERE transaction_type = 'إضافة' 
            AND date(created_at) BETWEEN ? AND ?
        """, (from_date, to_date))
        purchases = cur.fetchall()

        # 2. المبيعات النقدية
        cur.execute("""
            SELECT 
                created_at as date,
                'بيع نقدي' as type,
                item_name,
                quantity,
                price,
                total as amount,
                '' as customer,
                '' as supplier,
                'نقدي' as sale_type,
                '' as return_type
            FROM transactions 
            WHERE transaction_type = 'صرف' AND sale_type = 'نقدي'
            AND date(created_at) BETWEEN ? AND ?
        """, (from_date, to_date))
        cash_sales = cur.fetchall()

        # 3. المبيعات الآجلة
        cur.execute("""
            SELECT 
                created_at as date,
                'بيع آجل' as type,
                item_name,
                quantity,
                price,
                total as amount,
                customer_name as customer,
                '' as supplier,
                'آجل' as sale_type,
                '' as return_type
            FROM transactions 
            WHERE transaction_type = 'صرف' AND sale_type = 'آجل'
            AND date(created_at) BETWEEN ? AND ?
        """, (from_date, to_date))
        credit_sales = cur.fetchall()

        # 4. تسديدات العملاء (نقدية واردة)
        cur.execute("""
            SELECT 
                payment_date as date,
                'تسديد عميل' as type,
                note as item_name,
                0 as quantity,
                0 as price,
                amount as amount,
                customer_name as customer,
                '' as supplier,
                '' as sale_type,
                '' as return_type
            FROM customer_payments 
            WHERE date(payment_date) BETWEEN ? AND ?
        """, (from_date, to_date))
        customer_payments = cur.fetchall()

        # 5. تسديدات الموردين (نقدية صادرة)
        cur.execute("""
            SELECT 
                payment_date as date,
                'تسديد مورد' as type,
                note as item_name,
                0 as quantity,
                0 as price,
                amount as amount,
                '' as customer,
                supplier_name as supplier,
                '' as sale_type,
                '' as return_type
            FROM supplier_payments 
            WHERE date(payment_date) BETWEEN ? AND ?
        """, (from_date, to_date))
        supplier_payments = cur.fetchall()

        # ============================================================
        # 6. المرتجعات
        # ============================================================
        cur.execute("""
            SELECT 
                return_date as date,
                'مرتجع' as type,
                item_name,
                quantity,
                price,
                total as amount,
                '' as customer,
                '' as supplier,
                '' as sale_type,
                CASE 
                    WHEN original_transaction_type = 'إضافة' THEN 'مرتجع إضافة'
                    WHEN original_transaction_type = 'صرف' THEN 'مرتجع صرف'
                    ELSE ''
                END as return_type
            FROM returns 
            WHERE return_date BETWEEN ? AND ?
        """, (from_date, to_date))
        returns = cur.fetchall()

        conn.close()

        # دمج وترتيب جميع الحركات
        all_transactions = list(purchases) + list(cash_sales) + list(credit_sales) + list(customer_payments) + list(supplier_payments) + list(returns)
        all_transactions.sort(key=lambda x: x[0], reverse=True)  # ترتيب حسب التاريخ

        for i, trans in enumerate(all_transactions):
            date, trans_type, item_name, qty, price, amount, customer, supplier, sale_type, return_type = trans
            
            # تنسيق الأرقام
            qty_str = f"{qty:,.2f}" if qty > 0 else "-"
            price_str = f"{price:,.2f}" if price > 0 else "-"
            amount_str = f"{amount:,.2f}" if amount > 0 else "-"
            
            tag = "odd" if i % 2 else "even"
            self.details_tree.insert("", "end", values=(
                date[:10] if date else "-",
                trans_type,
                item_name or "-",
                qty_str,
                price_str,
                amount_str,
                customer or "-",
                supplier or "-",
                sale_type or "-",
                return_type or "-"
            ), tags=(tag,))

    def load_items_summary(self, from_date, to_date):
        """تحميل ملخص الأصناف مع مراعاة المرتجعات"""
        clear_tree(self.items_tree)

        conn = db_connect()
        cur = conn.cursor()

        # نحتاج لحساب الكميات مع مراعاة المرتجعات:
        # الكمية المشتراة = المشتريات - مرتجعات الإضافة
        # الكمية المباعة = المبيعات - مرتجعات الصرف
        cur.execute("""
            SELECT 
                i.code,
                i.name,
                i.unit,
                i.balance,
                COALESCE((
                    SELECT SUM(quantity) 
                    FROM transactions 
                    WHERE item_code = i.code 
                    AND transaction_type = 'إضافة'
                    AND date(created_at) BETWEEN ? AND ?
                ), 0) 
                - COALESCE((
                    SELECT SUM(quantity) 
                    FROM returns 
                    WHERE item_code = i.code 
                    AND original_transaction_type = 'إضافة'
                    AND return_date BETWEEN ? AND ?
                ), 0) as purchased,
                COALESCE((
                    SELECT SUM(quantity) 
                    FROM transactions 
                    WHERE item_code = i.code 
                    AND transaction_type = 'صرف'
                    AND date(created_at) BETWEEN ? AND ?
                ), 0) 
                - COALESCE((
                    SELECT SUM(quantity) 
                    FROM returns 
                    WHERE item_code = i.code 
                    AND original_transaction_type = 'صرف'
                    AND return_date BETWEEN ? AND ?
                ), 0) as sold,
                COALESCE((
                    SELECT SUM(total) 
                    FROM transactions 
                    WHERE item_code = i.code 
                    AND transaction_type = 'إضافة'
                    AND date(created_at) BETWEEN ? AND ?
                ), 0) 
                - COALESCE((
                    SELECT SUM(total) 
                    FROM returns 
                    WHERE item_code = i.code 
                    AND original_transaction_type = 'إضافة'
                    AND return_date BETWEEN ? AND ?
                ), 0) as purchase_value,
                COALESCE((
                    SELECT SUM(total) 
                    FROM transactions 
                    WHERE item_code = i.code 
                    AND transaction_type = 'صرف'
                    AND date(created_at) BETWEEN ? AND ?
                ), 0) 
                - COALESCE((
                    SELECT SUM(total) 
                    FROM returns 
                    WHERE item_code = i.code 
                    AND original_transaction_type = 'صرف'
                    AND return_date BETWEEN ? AND ?
                ), 0) as sale_value
            FROM items i
            ORDER BY i.name
        """, (
            from_date, to_date,  # purchased من transactions
            from_date, to_date,  # purchased من returns (إضافة)
            from_date, to_date,  # sold من transactions
            from_date, to_date,  # sold من returns (صرف)
            from_date, to_date,  # purchase_value من transactions
            from_date, to_date,  # purchase_value من returns (إضافة)
            from_date, to_date,  # sale_value من transactions
            from_date, to_date   # sale_value من returns (صرف)
        ))

        rows = cur.fetchall()
        conn.close()

        total_purchase_val = 0
        total_sale_val = 0

        for i, row in enumerate(rows):
            code, name, unit, balance, purchased, sold, purchase_value, sale_value = row
            profit = sale_value - purchase_value
            
            tag = "odd" if i % 2 else "even"
            self.items_tree.insert("", "end", values=(
                code,
                name,
                unit,
                f"{purchased:,.2f}",
                f"{sold:,.2f}",
                f"{balance:,.2f}",
                f"{purchase_value:,.2f}",
                f"{sale_value:,.2f}",
                f"{profit:,.2f}"
            ), tags=(tag,))

            total_purchase_val += purchase_value
            total_sale_val += sale_value

        total_profit = total_sale_val - total_purchase_val
        self.items_tree.insert("", "end", values=(
            "المجموع",
            "",
            "",
            "",
            "",
            "",
            f"{total_purchase_val:,.2f}",
            f"{total_sale_val:,.2f}",
            f"{total_profit:,.2f}"
        ), tags=("total",))

    def load_customers_summary(self, from_date, to_date):
        """تحميل ملخص العملاء مع مراعاة المرتجعات"""
        clear_tree(self.customers_tree)

        conn = db_connect()
        cur = conn.cursor()

        cur.execute("""
            SELECT 
                c.code,
                c.name,
                c.phone,
                COALESCE((
                    SELECT SUM(total) 
                    FROM transactions 
                    WHERE customer_code = c.code 
                    AND transaction_type = 'صرف' 
                    AND sale_type = 'آجل'
                    AND date(created_at) BETWEEN ? AND ?
                ), 0) 
                - COALESCE((
                    SELECT SUM(total) 
                    FROM returns 
                    WHERE item_code IN (SELECT code FROM items WHERE code = c.code) 
                    AND original_transaction_type = 'صرف'
                    AND return_date BETWEEN ? AND ?
                ), 0) as total_sales,
                COALESCE((
                    SELECT SUM(amount) 
                    FROM customer_payments 
                    WHERE customer_code = c.code 
                    AND date(payment_date) BETWEEN ? AND ?
                ), 0) as total_paid,
                c.balance
            FROM customers c
            WHERE c.balance != 0 
            OR EXISTS (
                SELECT 1 FROM transactions 
                WHERE customer_code = c.code 
                AND transaction_type = 'صرف' 
                AND sale_type = 'آجل'
                AND date(created_at) BETWEEN ? AND ?
            )
            ORDER BY c.name
        """, (
            from_date, to_date,  # total_sales من transactions
            from_date, to_date,  # total_sales من returns (صرف)
            from_date, to_date,  # total_paid
            from_date, to_date   # شرط الوجود
        ))

        rows = cur.fetchall()
        conn.close()

        total_sales = 0
        total_paid = 0
        total_balance = 0

        for i, row in enumerate(rows):
            code, name, phone, sales, paid, balance = row
            tag = "odd" if i % 2 else "even"
            self.customers_tree.insert("", "end", values=(
                code,
                name,
                phone or "-",
                f"{sales:,.2f}",
                f"{paid:,.2f}",
                f"{balance:,.2f}"
            ), tags=(tag,))

            total_sales += sales
            total_paid += paid
            total_balance += balance

        self.customers_tree.insert("", "end", values=(
            "المجموع",
            "",
            "",
            f"{total_sales:,.2f}",
            f"{total_paid:,.2f}",
            f"{total_balance:,.2f}"
        ), tags=("total",))

    def load_suppliers_summary(self, from_date, to_date):
        """تحميل ملخص الموردين مع مراعاة المرتجعات"""
        clear_tree(self.suppliers_tree)

        conn = db_connect()
        cur = conn.cursor()

        cur.execute("""
            SELECT 
                s.code,
                s.name,
                s.phone,
                COALESCE((
                    SELECT SUM(total) 
                    FROM transactions 
                    WHERE supplier_code = s.code 
                    AND transaction_type = 'إضافة'
                    AND date(created_at) BETWEEN ? AND ?
                ), 0) 
                - COALESCE((
                    SELECT SUM(total) 
                    FROM returns 
                    WHERE item_code IN (SELECT code FROM items WHERE code = s.code) 
                    AND original_transaction_type = 'إضافة'
                    AND return_date BETWEEN ? AND ?
                ), 0) as total_supplies,
                COALESCE((
                    SELECT SUM(amount) 
                    FROM supplier_payments 
                    WHERE supplier_code = s.code 
                    AND date(payment_date) BETWEEN ? AND ?
                ), 0) as total_paid,
                s.balance
            FROM suppliers s
            WHERE s.balance != 0 
            OR EXISTS (
                SELECT 1 FROM transactions 
                WHERE supplier_code = s.code 
                AND transaction_type = 'إضافة'
                AND date(created_at) BETWEEN ? AND ?
            )
            ORDER BY s.name
        """, (
            from_date, to_date,  # total_supplies من transactions
            from_date, to_date,  # total_supplies من returns (إضافة)
            from_date, to_date,  # total_paid
            from_date, to_date   # شرط الوجود
        ))

        rows = cur.fetchall()
        conn.close()

        total_supplies = 0
        total_paid = 0
        total_balance = 0

        for i, row in enumerate(rows):
            code, name, phone, supplies, paid, balance = row
            tag = "odd" if i % 2 else "even"
            self.suppliers_tree.insert("", "end", values=(
                code,
                name,
                phone or "-",
                f"{supplies:,.2f}",
                f"{paid:,.2f}",
                f"{balance:,.2f}"
            ), tags=(tag,))

            total_supplies += supplies
            total_paid += paid
            total_balance += balance

        self.suppliers_tree.insert("", "end", values=(
            "المجموع",
            "",
            "",
            f"{total_supplies:,.2f}",
            f"{total_paid:,.2f}",
            f"{total_balance:,.2f}"
        ), tags=("total",))

    def load_returns_summary(self, from_date, to_date):
        """تحميل جدول المرتجعات المنفصل"""
        clear_tree(self.returns_tree)

        conn = db_connect()
        cur = conn.cursor()

        cur.execute("""
            SELECT 
                id,
                original_transaction_id,
                original_transaction_type,
                item_code,
                item_name,
                quantity,
                price,
                total,
                return_date,
                reason
            FROM returns 
            WHERE return_date BETWEEN ? AND ?
            ORDER BY return_date DESC, id DESC
        """, (from_date, to_date))

        rows = cur.fetchall()
        conn.close()

        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            # تحديد نوع المرتجع
            return_type_display = "مرتجع إضافة" if row[2] == "إضافة" else "مرتجع صرف"
            self.returns_tree.insert("", "end", values=(
                row[0],
                row[1],
                return_type_display,
                row[3],
                row[4],
                f"{row[5]:,.2f}",
                f"{row[6]:,.2f}",
                f"{row[7]:,.2f}",
                row[8][:10] if row[8] else "-",
                row[9] or "-"
            ), tags=(tag,))

    def export_report(self):
        """تصدير التقرير إلى ملف مع المرتجعات"""
        from_date = self.from_date.get().strip()
        to_date = self.to_date.get().strip()

        if not from_date or not to_date:
            messagebox.showwarning("تنبيه", "يرجى إدخال تاريخ البداية والنهاية")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")],
            title="حفظ التقرير المالي"
        )

        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"{'='*120}\n")
                f.write(f"التقرير المالي التفصيلي (مع المرتجعات)\n")
                f.write(f"الفترة من: {from_date} إلى: {to_date}\n")
                f.write(f"تاريخ التقرير: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*120}\n\n")

                # الملخص المالي
                f.write("📊 الملخص المالي\n")
                f.write(f"{'-'*80}\n")
                f.write(f"إجمالي المشتريات: {self.stats_cards['total_purchases'].cget('text')}\n")
                f.write(f"إجمالي المبيعات: {self.stats_cards['total_sales'].cget('text')}\n")
                f.write(f"المبيعات النقدية: {self.stats_cards['total_cash_sales'].cget('text')}\n")
                f.write(f"المبيعات الآجلة: {self.stats_cards['total_credit_sales'].cget('text')}\n")
                f.write(f"تسديدات العملاء: {self.stats_cards['total_customer_payments'].cget('text')}\n")
                f.write(f"تسديدات الموردين: {self.stats_cards['total_supplier_payments'].cget('text')}\n")
                f.write(f"مرتجعات موردين (إضافة): {self.stats_cards['total_returns_in'].cget('text')}\n")
                f.write(f"مرتجعات عملاء (صرف): {self.stats_cards['total_returns_out'].cget('text')}\n")
                f.write(f"صافي النقدية: {self.stats_cards['net_cash'].cget('text')}\n")
                f.write(f"صافي الربح: {self.stats_cards['net_profit'].cget('text')}\n")
                f.write(f"{'='*120}\n\n")

                # تفاصيل الحركات
                f.write("📋 تفاصيل الحركات\n")
                f.write(f"{'-'*120}\n")
                f.write(f"{'التاريخ':<12} {'نوع الحركة':<18} {'البيان':<20} {'الكمية':<10} {'السعر':<10} {'المبلغ':<14} {'العميل':<16} {'المورد':<16} {'نوع البيع':<12} {'نوع المرتجع':<12}\n")
                f.write(f"{'-'*120}\n")

                for item in self.details_tree.get_children():
                    values = self.details_tree.item(item)["values"]
                    f.write(f"{values[0]:<12} {values[1]:<18} {values[2]:<20} {values[3]:<10} {values[4]:<10} {values[5]:<14} {values[6]:<16} {values[7]:<16} {values[8]:<12} {values[9]:<12}\n")

                f.write(f"\n{'='*120}\n\n")

                # ملخص الأصناف
                f.write("📦 ملخص الأصناف\n")
                f.write(f"{'-'*100}\n")
                f.write(f"{'الكود':<10} {'الصنف':<20} {'الوحدة':<8} {'مشترى':<12} {'مباع':<12} {'الرصيد':<12} {'قيمة الشراء':<14} {'قيمة البيع':<14} {'الربح':<12}\n")
                f.write(f"{'-'*100}\n")

                for item in self.items_tree.get_children():
                    values = self.items_tree.item(item)["values"]
                    f.write(f"{values[0]:<10} {values[1]:<20} {values[2]:<8} {values[3]:<12} {values[4]:<12} {values[5]:<12} {values[6]:<14} {values[7]:<14} {values[8]:<12}\n")

                f.write(f"\n{'='*120}\n\n")

                # العملاء
                f.write("👤 تفاصيل العملاء (آجل)\n")
                f.write(f"{'-'*100}\n")
                f.write(f"{'الكود':<10} {'الاسم':<20} {'الهاتف':<15} {'إجمالي المشتريات':<20} {'المسدد':<15} {'الرصيد':<12}\n")
                f.write(f"{'-'*100}\n")

                for item in self.customers_tree.get_children():
                    values = self.customers_tree.item(item)["values"]
                    f.write(f"{values[0]:<10} {values[1]:<20} {values[2]:<15} {values[3]:<20} {values[4]:<15} {values[5]:<12}\n")

                f.write(f"\n{'='*120}\n\n")

                # الموردين
                f.write("🏢 تفاصيل الموردين\n")
                f.write(f"{'-'*100}\n")
                f.write(f"{'الكود':<10} {'الاسم':<20} {'الهاتف':<15} {'إجمالي التوريدات':<20} {'المسدد':<15} {'الرصيد':<12}\n")
                f.write(f"{'-'*100}\n")

                for item in self.suppliers_tree.get_children():
                    values = self.suppliers_tree.item(item)["values"]
                    f.write(f"{values[0]:<10} {values[1]:<20} {values[2]:<15} {values[3]:<20} {values[4]:<15} {values[5]:<12}\n")

                f.write(f"\n{'='*120}\n\n")

                # المرتجعات
                f.write("↩ تفاصيل المرتجعات\n")
                f.write(f"{'-'*100}\n")
                f.write(f"{'#':<6} {'رقم الفاتورة':<12} {'نوع المرتجع':<16} {'كود الصنف':<12} {'اسم الصنف':<20} {'الكمية':<10} {'السعر':<10} {'الإجمالي':<12} {'تاريخ المرتجع':<14} {'السبب':<18}\n")
                f.write(f"{'-'*100}\n")

                for item in self.returns_tree.get_children():
                    values = self.returns_tree.item(item)["values"]
                    f.write(f"{values[0]:<6} {values[1]:<12} {values[2]:<16} {values[3]:<12} {values[4]:<20} {values[5]:<10} {values[6]:<10} {values[7]:<12} {values[8]:<14} {values[9]:<18}\n")

                f.write(f"\n{'='*120}\n")

            messagebox.showinfo("نجاح", f"✅ تم تصدير التقرير بنجاح إلى:\n{file_path}")

        except Exception as e:
            messagebox.showerror("خطأ", f"❌ حدث خطأ أثناء التصدير:\n{str(e)}")

    def on_show(self):
        self.load_report()