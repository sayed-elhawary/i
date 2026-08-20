# pages/activation_page.py
import tkinter as tk
import os
from config import COLORS, FONT, resource_path
from auth import verify_activation_code, save_activation
from widgets import button, label

# استيراد دوال ومتغيرات التجربة (بدون ACTIVATED_FILE)
from trial import (
    get_trial_data,
    start_trial,
    check_trial_status,
    MAX_ITEMS_TRIAL,
    MAX_TRANSACTIONS_TRIAL,
    TRIAL_DAYS,
    is_activated
)

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class ActivationPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#F3F4F6")
        self.controller = controller

        left = tk.Frame(self, bg="#111827")
        left.pack(side="right", fill="both", expand=True)
        center = tk.Frame(left, bg="#111827")
        center.place(relx=0.5, rely=0.5, anchor="center")

        self.logo_image = None
        logo_path = resource_path('logoo.png')

        if PIL_AVAILABLE and os.path.exists(logo_path):
            try:
                img = Image.open(logo_path)
                img = img.resize((140, 140), Image.Resampling.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(img)
                logo_label = tk.Label(center, image=self.logo_image, bg="#111827")
                logo_label.pack(pady=(0, 10))
            except Exception:
                tk.Label(center, text="🔑", font=("Segoe UI Emoji", 60), bg="#111827").pack(pady=(0, 10))
        else:
            tk.Label(center, text="🔑", font=("Segoe UI Emoji", 60), bg="#111827").pack(pady=(0, 10))

        tk.Label(center, text="تفعيل البرنامج", font=(FONT, 26, "bold"), fg="white", bg="#111827").pack()
        tk.Label(center, text="أدخل رمز التفعيل المقدم من المطور", font=(FONT, 12),
                 fg="#9CA3AF", bg="#111827").pack(pady=6)

        right = tk.Frame(self, bg="white")
        right.pack(side="left", fill="both", expand=True)

        # الإطار الخاص بالنموذج
        form = tk.Frame(right, bg="white")
        form.place(relx=0.5, rely=0.45, anchor="center")

        label(form, "🔐 تفعيل التطبيق", size=24, bold=True, bg="white").pack(anchor="e")
        label(form, "أدخل رمز التفعيل (مرة واحدة فقط)", size=12,
              fg=COLORS["text_muted"], bg="white").pack(anchor="e", pady=(4, 10))

        self.activation_entry = tk.Entry(form, width=32, font=(FONT, 14),
                                         justify="center", show="•",
                                         relief="solid", bd=1, highlightthickness=1,
                                         highlightbackground=COLORS["border"], highlightcolor=COLORS["primary"],
                                         bg="white", fg=COLORS["text"], insertbackground=COLORS["text"])
        self.activation_entry.pack(anchor="e", pady=(0, 8), ipady=8)

        self.toggle_btn = button(form, "👁️ إظهار", self.toggle_activation_visibility,
                                 bg=COLORS["gray"], size=10, padx=10, pady=4)
        self.toggle_btn.pack(anchor="e", pady=(0, 8))

        button(form, "🔓 تفعيل", self.activate, bg=COLORS["success"], size=13,
               padx=20, pady=10).pack(anchor="e", fill="x")

        self.error = tk.Label(form, text="", fg=COLORS["danger"], bg="white", font=(FONT, 11))
        self.error.pack(anchor="e", pady=6)

        self.activation_entry.bind("<Return>", lambda e: self.activate())
        self.password_visible = False

        # عرض معلومات النسخة التجريبية في أسفل الصفحة
        self.show_trial_info(right)

    def show_trial_info(self, parent_frame):
        """عرض معلومات التجربة (الأيام المتبقية والحدود)"""
        info_frame = tk.Frame(parent_frame, bg="white")
        info_frame.place(relx=0.5, rely=0.90, anchor="center")

        # إذا كان البرنامج مفعلاً بالكامل
        if is_activated():
            tk.Label(info_frame, text="✅ البرنامج مفعّل بالكامل",
                     font=(FONT, 12, "bold"), fg="#22C55E", bg="white").pack()
            return

        status = check_trial_status()
        trial_data = get_trial_data()

        if trial_data:
            if status.get("tampered", False):
                tk.Label(info_frame, text="⚠️ تم اكتشاف تغيير في تاريخ النظام! يرجى التفعيل الدائم.",
                         font=(FONT, 12, "bold"), fg="#EF4444", bg="white").pack()
                return

            if status["valid"]:
                days_left = status["days_left"]
                color = "#22C55E" if days_left > 3 else "#F59E0B" if days_left > 1 else "#EF4444"
                tk.Label(info_frame,
                         text=f"📅 متبقي {days_left} يوم من أصل {TRIAL_DAYS} أيام",
                         font=(FONT, 12), fg=color, bg="white").pack()
            else:
                tk.Label(info_frame,
                         text=f"⏰ انتهت النسخة التجريبية",
                         font=(FONT, 12, "bold"), fg="#EF4444", bg="white").pack()
        else:
            # لم تبدأ التجربة بعد
            tk.Label(info_frame,
                     text="🔑 لبدء النسخة التجريبية استخدم الرمز: TRIAL10",
                     font=(FONT, 11, "bold"), fg="#3B82F6", bg="white").pack()

        # عرض حدود الاستخدام
        tk.Label(info_frame,
                 text=f"📦 الحدود: {MAX_ITEMS_TRIAL} صنف  -  {MAX_TRANSACTIONS_TRIAL} معاملة",
                 font=(FONT, 10), fg="#6B7280", bg="white").pack()

    def toggle_activation_visibility(self):
        if self.password_visible:
            self.activation_entry.configure(show="•")
            self.password_visible = False
            self.toggle_btn.configure(text="👁️ إظهار")
        else:
            self.activation_entry.configure(show="")
            self.password_visible = True
            self.toggle_btn.configure(text="🙈 إخفاء")

    def activate(self):
        code = self.activation_entry.get().strip()
        if not code:
            self.error.configure(text="❌ الرجاء إدخال رمز التفعيل", fg=COLORS["danger"])
            return

        # معالجة رمز بدء التجربة
        if code.upper() == "TRIAL10":
            if start_trial():
                self.error.configure(text="✅ تم بدء النسخة التجريبية بنجاح!", fg=COLORS["success"])
                self.controller.after(1000, self.controller.show_login)
            else:
                # قد تكون التجربة بدأت مسبقاً
                self.error.configure(text="⚠️ النسخة التجريبية موجودة بالفعل", fg=COLORS["warning"])
                self.controller.after(500, self.controller.show_login)
            return

        # معالجة رمز التفعيل الدائم
        if verify_activation_code(code):
            if save_activation(code):
                self.error.configure(text="✅ تم التفعيل بنجاح!", fg=COLORS["success"])
                self.controller.after(1000, self.controller.show_login)
            else:
                self.error.configure(text="❌ فشل حفظ رمز التفعيل", fg=COLORS["danger"])
        else:
            self.error.configure(text="❌ رمز التفعيل غير صحيح", fg=COLORS["danger"])