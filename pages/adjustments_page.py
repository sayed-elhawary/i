import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from config import COLORS
from database import db_connect, add_adjustment, get_adjustments, delete_adjustment, search_items_multi
from styles import style_treeview

class AdjustmentsPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.selected_item = None
        self._build_ui()
        self.refresh_table()

    def _build_ui(self):
        # ===== إطار الرأس مع زر الرجوع =====
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", padx=20, pady=(20, 10))

        # زر الرجوع (على اليسار)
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

        # عنوان الصفحة
        title_label = tk.Label(
            header,
            text="تسوية الكميات",
            font=("Arial", 18, "bold"),
            bg=COLORS["bg"]
        )
        title_label.pack(side="right")

        # ===== إطار النموذج =====
        form_frame = tk.LabelFrame(self, text="تسوية جديدة", font=("Arial", 12), bg=COLORS["bg"], fg=COLORS["text"])
        form_frame.pack(fill="x", padx=20, pady=10)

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

        # تفاصيل الصنف
        row2 = tk.Frame(form_frame, bg=COLORS["bg"])
        row2.pack(fill="x", padx=10, pady=5)

        tk.Label(row2, text="الكود:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.code_var = tk.StringVar()
        tk.Entry(row2, textvariable=self.code_var, state="readonly", width=15, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row2, text="الاسم:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.name_var = tk.StringVar()
        tk.Entry(row2, textvariable=self.name_var, state="readonly", width=20, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row2, text="الرصيد الحالي:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.old_balance_var = tk.StringVar()
        tk.Entry(row2, textvariable=self.old_balance_var, state="readonly", width=10, font=("Arial", 10)).pack(side="right", padx=5)

        # الرصيد الجديد والسبب
        row3 = tk.Frame(form_frame, bg=COLORS["bg"])
        row3.pack(fill="x", padx=10, pady=5)

        tk.Label(row3, text="الرصيد الجديد:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.new_balance_var = tk.StringVar()
        tk.Entry(row3, textvariable=self.new_balance_var, width=15, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row3, text="التاريخ:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        tk.Entry(row3, textvariable=self.date_var, width=15, font=("Arial", 10)).pack(side="right", padx=5)

        tk.Label(row3, text="السبب:", bg=COLORS["bg"], font=("Arial", 10)).pack(side="right", padx=5)
        self.reason_var = tk.StringVar()
        tk.Entry(row3, textvariable=self.reason_var, width=30, font=("Arial", 10)).pack(side="right", padx=5)

        btn_frame = tk.Frame(form_frame, bg=COLORS["bg"])
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="تسوية الكمية", command=self.add_adjustment, bg=COLORS["primary"], fg="white", font=("Arial", 10, "bold")).pack(side="right", padx=5)

        # جدول التسويات
        table_frame = tk.LabelFrame(self, text="سجل التسويات", font=("Arial", 12), bg=COLORS["bg"], fg=COLORS["text"])
        table_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.tree = ttk.Treeview(table_frame, columns=("id", "code", "name", "old", "new", "diff", "reason", "date"), show="headings", height=15)
        self.tree.heading("id", text="الرقم")
        self.tree.heading("code", text="الكود")
        self.tree.heading("name", text="الاسم")
        self.tree.heading("old", text="الرصيد القديم")
        self.tree.heading("new", text="الرصيد الجديد")
        self.tree.heading("diff", text="الفرق")
        self.tree.heading("reason", text="السبب")
        self.tree.heading("date", text="التاريخ")
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("code", width=100, anchor="center")
        self.tree.column("name", width=150)
        self.tree.column("old", width=80, anchor="center")
        self.tree.column("new", width=80, anchor="center")
        self.tree.column("diff", width=80, anchor="center")
        self.tree.column("reason", width=150)
        self.tree.column("date", width=100, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=5, pady=5)

        control_frame = tk.Frame(table_frame, bg=COLORS["bg"])
        control_frame.pack(pady=5)
        tk.Button(control_frame, text="حذف المحدد", command=self.delete_selected, bg="#d9534f", fg="white", font=("Arial", 10)).pack(side="right", padx=5)
        tk.Button(control_frame, text="تحديث الجدول", command=self.refresh_table, bg=COLORS["primary"], fg="white", font=("Arial", 10)).pack(side="right", padx=5)

        style_treeview()

    def go_back(self):
        """العودة إلى لوحة التحكم"""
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
            self.old_balance_var.set(str(row[2]))
            self.selected_item = row

    def add_adjustment(self):
        if not self.selected_item:
            messagebox.showerror("خطأ", "يرجى اختيار صنف أولاً")
            return
        code = self.code_var.get()
        name = self.name_var.get()
        try:
            new_balance = float(self.new_balance_var.get())
        except ValueError:
            messagebox.showerror("خطأ", "الرصيد الجديد يجب أن يكون رقمًا")
            return
        if new_balance < 0:
            messagebox.showerror("خطأ", "الرصيد لا يمكن أن يكون سالبًا")
            return
        old_balance = float(self.old_balance_var.get())
        if new_balance == old_balance:
            messagebox.showwarning("تنبيه", "الرصيد الجديد يساوي القديم، لا حاجة للتسوية")
            return
        date = self.date_var.get().strip()
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        reason = self.reason_var.get().strip()
        if not reason:
            messagebox.showerror("خطأ", "يرجى إدخال سبب التسوية")
            return

        try:
            add_adjustment(code, name, old_balance, new_balance, reason, date)
            messagebox.showinfo("نجاح", "تمت التسوية بنجاح")
            self.refresh_table()
            self.new_balance_var.set("")
            self.reason_var.set("")
            self.selected_item = None
            self.code_var.set("")
            self.name_var.set("")
            self.old_balance_var.set("")
            self.items_listbox.delete(0, tk.END)
            self.search_var.set("")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء التسوية: {str(e)}")

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        records = get_adjustments(limit=500)
        for rec in records:
            self.tree.insert("", "end", values=rec)

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تنبيه", "يرجى اختيار سجل للحذف")
            return
        if not messagebox.askyesno("تأكيد", "هل أنت متأكد من حذف هذه التسوية؟ سيتم إعادة الرصيد القديم."):
            return
        item = self.tree.item(selected[0])
        adj_id = item["values"][0]
        try:
            delete_adjustment(adj_id)
            messagebox.showinfo("نجاح", "تم حذف التسوية وإعادة الرصيد")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء الحذف: {str(e)}")

    def on_show(self):
        self.refresh_table()