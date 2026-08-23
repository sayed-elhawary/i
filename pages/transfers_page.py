# pages/transfers_page.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from config import COLORS
from database import (
    db_connect,
    add_transfer,
    get_transfers,
    delete_transfer,
    search_items_multi,
    get_stores,
    add_store,
    delete_store
)
from styles import style_treeview

class TransfersPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.selected_item = None
        self.selected_store_id = None
        self.filter_store_id = None  # للمصفاة
        self._build_ui()
        self.refresh_table()
        self.refresh_stores_list()
        self.refresh_filter_stores()

    def _build_ui(self):
        # ===== إطار الرأس مع زر الرجوع =====
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", padx=20, pady=(20, 10))

        back_btn = tk.Button(
            header,
            text="← رجوع",
            command=self.go_back,
            font=("Arial", 10, "bold"),
            bg=COLORS.get("secondary", "#6c757d"),
            fg="white",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2"
        )
        back_btn.pack(side="left")

        title_label = tk.Label(
            header,
            text="تحويل الأصناف إلى مخزن فرعي",
            font=("Arial", 18, "bold"),
            bg=COLORS["bg"]
        )
        title_label.pack(side="right")

        # ===== إطار إدارة المخازن الفرعية =====
        store_frame = tk.LabelFrame(
            self,
            text="إدارة المخازن الفرعية",
            font=("Arial", 12),
            bg=COLORS["bg"],
            fg=COLORS.get("text", "#333")
        )
        store_frame.pack(fill="x", padx=20, pady=5)

        # إضافة مخزن جديد
        add_store_frame = tk.Frame(store_frame, bg=COLORS["bg"])
        add_store_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(add_store_frame, text="اسم المخزن الجديد:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.new_store_name_var = tk.StringVar()
        self.new_store_name_entry = tk.Entry(add_store_frame, textvariable=self.new_store_name_var, width=20, font=("Arial", 10))
        self.new_store_name_entry.pack(side="right", padx=5)

        tk.Label(add_store_frame, text="الوصف:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.new_store_desc_var = tk.StringVar()
        self.new_store_desc_entry = tk.Entry(add_store_frame, textvariable=self.new_store_desc_var, width=25, font=("Arial", 10))
        self.new_store_desc_entry.pack(side="right", padx=5)

        add_store_btn = tk.Button(
            add_store_frame,
            text="إضافة مخزن",
            command=self.add_new_store,
            bg=COLORS.get("success", "#28a745"),
            fg="white",
            font=("Arial", 10),
            padx=10,
            cursor="hand2"
        )
        add_store_btn.pack(side="right", padx=5)

        # قائمة المخازن الحالية (لاختيار المخزن عند التحويل)
        store_list_frame = tk.Frame(store_frame, bg=COLORS["bg"])
        store_list_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(store_list_frame, text="المخازن المتاحة:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)

        self.stores_combobox = ttk.Combobox(
            store_list_frame,
            state="readonly",
            width=30,
            font=("Arial", 10)
        )
        self.stores_combobox.pack(side="right", padx=5)
        self.stores_combobox.bind("<<ComboboxSelected>>", self.on_store_selected)

        # زر حذف المخزن المحدد
        delete_store_btn = tk.Button(
            store_list_frame,
            text="حذف المخزن المحدد",
            command=self.delete_selected_store,
            bg="#d9534f",
            fg="white",
            font=("Arial", 10),
            padx=10,
            cursor="hand2"
        )
        delete_store_btn.pack(side="right", padx=5)

        # ===== إطار نموذج التحويل =====
        form_frame = tk.LabelFrame(
            self,
            text="تحويل جديد",
            font=("Arial", 12),
            bg=COLORS["bg"],
            fg=COLORS.get("text", "#333")
        )
        form_frame.pack(fill="x", padx=20, pady=5)

        # البحث عن الصنف
        row1 = tk.Frame(form_frame, bg=COLORS["bg"])
        row1.pack(fill="x", padx=10, pady=5)

        tk.Label(row1, text="البحث عن صنف:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(row1, textvariable=self.search_var, width=30, font=("Arial", 10))
        self.search_entry.pack(side="right", padx=5)
        self.search_entry.bind("<KeyRelease>", self.on_search)

        self.items_listbox = tk.Listbox(row1, height=4, width=50, font=("Arial", 10))
        self.items_listbox.pack(side="right", padx=5)
        self.items_listbox.bind("<<ListboxSelect>>", self.on_item_select)

        # تفاصيل الصنف المختار
        row2 = tk.Frame(form_frame, bg=COLORS["bg"])
        row2.pack(fill="x", padx=10, pady=5)

        tk.Label(row2, text="الكود:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.code_var = tk.StringVar()
        tk.Entry(row2, textvariable=self.code_var, state="readonly", width=15, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row2, text="الاسم:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.name_var = tk.StringVar()
        tk.Entry(row2, textvariable=self.name_var, state="readonly", width=20, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row2, text="الرصيد الحالي:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.balance_var = tk.StringVar()
        tk.Entry(row2, textvariable=self.balance_var, state="readonly", width=10, font=("Arial", 10)).pack(side="right", padx=5)

        # الكمية والتاريخ والملاحظة
        row3 = tk.Frame(form_frame, bg=COLORS["bg"])
        row3.pack(fill="x", padx=10, pady=5)

        tk.Label(row3, text="الكمية:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.qty_var = tk.StringVar()
        tk.Entry(row3, textvariable=self.qty_var, width=15, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row3, text="التاريخ:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        tk.Entry(row3, textvariable=self.date_var, width=15, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row3, text="الملاحظة:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.note_var = tk.StringVar()
        tk.Entry(row3, textvariable=self.note_var, width=30, font=("Arial", 10)).pack(side="right", padx=5)

        # زر التحويل
        btn_frame = tk.Frame(form_frame, bg=COLORS["bg"])
        btn_frame.pack(pady=10)
        tk.Button(
            btn_frame,
            text="تحويل",
            command=self.add_transfer,
            bg=COLORS.get("primary", "#007bff"),
            fg="white",
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
            cursor="hand2"
        ).pack(side="right", padx=5)

        # ===== إطار التصفية =====
        filter_frame = tk.LabelFrame(
            self,
            text="تصفية التحويلات حسب المخزن",
            font=("Arial", 12),
            bg=COLORS["bg"],
            fg=COLORS.get("text", "#333")
        )
        filter_frame.pack(fill="x", padx=20, pady=5)

        filter_row = tk.Frame(filter_frame, bg=COLORS["bg"])
        filter_row.pack(fill="x", padx=10, pady=5)

        tk.Label(filter_row, text="اختر المخزن:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)

        self.filter_combobox = ttk.Combobox(
            filter_row,
            state="readonly",
            width=30,
            font=("Arial", 10)
        )
        self.filter_combobox.pack(side="right", padx=5)
        self.filter_combobox.bind("<<ComboboxSelected>>", self.on_filter_store_selected)

        filter_btn = tk.Button(
            filter_row,
            text="تصفية",
            command=self.apply_filter,
            bg=COLORS.get("primary", "#007bff"),
            fg="white",
            font=("Arial", 10),
            padx=10,
            cursor="hand2"
        )
        filter_btn.pack(side="right", padx=5)

        clear_filter_btn = tk.Button(
            filter_row,
            text="إلغاء التصفية (عرض الكل)",
            command=self.clear_filter,
            bg=COLORS.get("secondary", "#6c757d"),
            fg="white",
            font=("Arial", 10),
            padx=10,
            cursor="hand2"
        )
        clear_filter_btn.pack(side="right", padx=5)

        # ===== جدول التحويلات =====
        table_frame = tk.LabelFrame(
            self,
            text="سجل التحويلات",
            font=("Arial", 12),
            bg=COLORS["bg"],
            fg=COLORS.get("text", "#333")
        )
        table_frame.pack(fill="both", expand=True, padx=20, pady=5)

        self.tree = ttk.Treeview(
            table_frame,
            columns=("id", "code", "name", "qty", "store", "date", "note"),
            show="headings",
            height=15
        )
        self.tree.heading("id", text="الرقم")
        self.tree.heading("code", text="الكود")
        self.tree.heading("name", text="الاسم")
        self.tree.heading("qty", text="الكمية")
        self.tree.heading("store", text="المخزن الفرعي")
        self.tree.heading("date", text="التاريخ")
        self.tree.heading("note", text="الملاحظة")
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("code", width=100, anchor="center")
        self.tree.column("name", width=150)
        self.tree.column("qty", width=80, anchor="center")
        self.tree.column("store", width=150)
        self.tree.column("date", width=100, anchor="center")
        self.tree.column("note", width=200)
        self.tree.pack(fill="both", expand=True, padx=5, pady=5)

        control_frame = tk.Frame(table_frame, bg=COLORS["bg"])
        control_frame.pack(pady=5)
        tk.Button(
            control_frame,
            text="حذف المحدد",
            command=self.delete_selected,
            bg="#d9534f",
            fg="white",
            font=("Arial", 10),
            padx=10,
            cursor="hand2"
        ).pack(side="right", padx=5)
        tk.Button(
            control_frame,
            text="تحديث الجدول",
            command=self.refresh_table,
            bg=COLORS.get("primary", "#007bff"),
            fg="white",
            font=("Arial", 10),
            padx=10,
            cursor="hand2"
        ).pack(side="right", padx=5)

        style_treeview()

    # ===== دوال إدارة المخازن =====

    def refresh_stores_list(self):
        """تحديث قائمة المخازن في الـ Combobox الخاص بالتحويل"""
        stores = get_stores()
        self.stores_combobox['values'] = [f"{s[0]} - {s[1]}" for s in stores]  # id - name
        if stores:
            self.stores_combobox.set(f"{stores[0][0]} - {stores[0][1]}")
            self.selected_store_id = stores[0][0]
        else:
            self.stores_combobox.set("")
            self.selected_store_id = None

    def refresh_filter_stores(self):
        """تحديث قائمة المخازن في Combobox التصفية (مع خيار الكل)"""
        stores = get_stores()
        values = ["الكل"] + [f"{s[0]} - {s[1]}" for s in stores]
        self.filter_combobox['values'] = values
        if values:
            self.filter_combobox.set("الكل")
            self.filter_store_id = None
        else:
            self.filter_combobox.set("")
            self.filter_store_id = None

    def on_store_selected(self, event):
        """عند اختيار مخزن من القائمة (للتحويل)"""
        selected = self.stores_combobox.get()
        if selected:
            try:
                store_id = int(selected.split(" - ")[0])
                self.selected_store_id = store_id
            except:
                self.selected_store_id = None

    def on_filter_store_selected(self, event):
        """عند اختيار مخزن من قائمة التصفية"""
        selected = self.filter_combobox.get()
        if selected == "الكل":
            self.filter_store_id = None
        elif selected:
            try:
                store_id = int(selected.split(" - ")[0])
                self.filter_store_id = store_id
            except:
                self.filter_store_id = None

    def add_new_store(self):
        """إضافة مخزن فرعي جديد"""
        name = self.new_store_name_var.get().strip()
        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم المخزن")
            return
        desc = self.new_store_desc_var.get().strip()
        store_id = add_store(name, desc)
        if store_id is None:
            messagebox.showerror("خطأ", "اسم المخزن موجود مسبقاً")
            return
        messagebox.showinfo("نجاح", f"تم إضافة المخزن '{name}' بنجاح")
        self.new_store_name_var.set("")
        self.new_store_desc_var.set("")
        self.refresh_stores_list()
        self.refresh_filter_stores()

    def delete_selected_store(self):
        """حذف المخزن المحدد في القائمة (للتحويل)"""
        if self.selected_store_id is None:
            messagebox.showwarning("تنبيه", "يرجى اختيار مخزن للحذف")
            return
        selected = self.stores_combobox.get()
        if not selected:
            return
        store_name = selected.split(" - ")[1]
        if not messagebox.askyesno("تأكيد", f"هل أنت متأكد من حذف المخزن '{store_name}'؟\n(لن يمكن حذفه إذا كان عليه تحويلات)"):
            return
        if delete_store(self.selected_store_id):
            messagebox.showinfo("نجاح", f"تم حذف المخزن '{store_name}'")
            self.refresh_stores_list()
            self.refresh_filter_stores()
        else:
            messagebox.showerror("خطأ", "لا يمكن حذف المخزن لأنه يحتوي على تحويلات مسجلة")

    # ===== دوال التصفية =====

    def apply_filter(self):
        """تطبيق التصفية حسب المخزن المحدد"""
        self.refresh_table()

    def clear_filter(self):
        """إلغاء التصفية وعرض جميع التحويلات"""
        self.filter_combobox.set("الكل")
        self.filter_store_id = None
        self.refresh_table()

    # ===== دوال التحويل =====

    def go_back(self):
        self.controller.show_dashboard()

    def on_search(self, event):
        search_text = self.search_var.get().strip()
        if not search_text:
            self.items_listbox.delete(0, tk.END)
            return
        items = search_items_multi(search_text, limit=10)
        self.items_listbox.delete(0, tk.END)
        for item in items:
            self.items_listbox.insert(tk.END, f"{item[0]} - {item[1]} (الرصيد: {item[3]})")
        self.items_listbox.bind("<<ListboxSelect>>", self.on_item_select)

    def on_item_select(self, event):
        selection = self.items_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        text = self.items_listbox.get(index)
        code = text.split(" - ")[0].strip()
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("SELECT code, name, balance FROM items WHERE code = ?", (code,))
        row = cur.fetchone()
        conn.close()
        if row:
            self.code_var.set(row[0])
            self.name_var.set(row[1])
            self.balance_var.set(str(row[2]))
            self.selected_item = row

    def add_transfer(self):
        if not self.selected_item:
            messagebox.showerror("خطأ", "يرجى اختيار صنف أولاً")
            return
        if self.selected_store_id is None:
            messagebox.showerror("خطأ", "يرجى اختيار مخزن فرعي من القائمة")
            return
        code = self.code_var.get()
        name = self.name_var.get()
        try:
            qty = float(self.qty_var.get())
        except ValueError:
            messagebox.showerror("خطأ", "الكمية يجب أن تكون رقمًا")
            return
        if qty <= 0:
            messagebox.showerror("خطأ", "الكمية يجب أن تكون أكبر من صفر")
            return
        current_balance = float(self.balance_var.get())
        if qty > current_balance:
            messagebox.showerror("خطأ", f"الكمية المطلوبة ({qty}) أكبر من الرصيد المتاح ({current_balance})")
            return
        date = self.date_var.get().strip()
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        note = self.note_var.get().strip()

        try:
            add_transfer(code, name, qty, self.selected_store_id, date, note)
            messagebox.showinfo("نجاح", "تم التحويل بنجاح")
            self.refresh_table()
            # إعادة تعيين الحقول
            self.qty_var.set("")
            self.note_var.set("")
            self.selected_item = None
            self.code_var.set("")
            self.name_var.set("")
            self.balance_var.set("")
            self.items_listbox.delete(0, tk.END)
            self.search_var.set("")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء التحويل: {str(e)}")

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        # استدعاء get_transfers مع filter_store_id إذا كان محدداً
        records = get_transfers(store_id=self.filter_store_id, limit=500)
        for rec in records:
            # rec: (id, code, name, qty, store_name, date, note, created_at)
            self.tree.insert("", "end", values=(rec[0], rec[1], rec[2], rec[3], rec[4], rec[5], rec[6]))

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تنبيه", "يرجى اختيار سجل للحذف")
            return
        if not messagebox.askyesno("تأكيد", "هل أنت متأكد من حذف هذا التحويل؟ سيتم إعادة الكمية إلى المخزن الرئيسي."):
            return
        item = self.tree.item(selected[0])
        transfer_id = item["values"][0]
        try:
            delete_transfer(transfer_id)
            messagebox.showinfo("نجاح", "تم حذف التحويل وإعادة الكمية")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء الحذف: {str(e)}")

    def on_show(self):
        self.refresh_table()
        self.refresh_stores_list()
        self.refresh_filter_stores()

def get_transfers(from_date=None, to_date=None, store_id=None, limit=500):
    """
    استرجاع سجل التحويلات مع إمكانية التصفية بالتاريخ و/أو المخزن.
    """
    conn = db_connect()
    cur = conn.cursor()
    query = """
        SELECT 
            t.id, 
            t.item_code, 
            t.item_name, 
            t.quantity, 
            s.name AS store_name, 
            t.date, 
            t.note, 
            t.created_at
        FROM transfers t
        INNER JOIN stores s ON t.store_id = s.id
        WHERE 1=1
    """
    params = []
    if from_date:
        query += " AND t.date >= ?"
        params.append(from_date)
    if to_date:
        query += " AND t.date <= ?"
        params.append(to_date)
    if store_id is not None:
        query += " AND t.store_id = ?"
        params.append(store_id)
    query += " ORDER BY t.date DESC, t.id DESC LIMIT ?"
    params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows