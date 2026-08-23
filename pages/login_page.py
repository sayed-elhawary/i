# pages/login_page.py
import tkinter as tk
import os
from config import COLORS, FONT, resource_path
from widgets import label, entry, button
from PIL import Image, ImageTk
from trial import check_trial_status, is_activated, TRIAL_DAYS

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class LoginPage(tk.Frame):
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
                tk.Label(center, text="📦", font=("Segoe UI Emoji", 60), bg="#111827").pack(pady=(0, 10))
        else:
            tk.Label(center, text="📦", font=("Segoe UI Emoji", 60), bg="#111827").pack(pady=(0, 10))

        tk.Label(center, text="إدارة المخزون", font=(FONT, 26, "bold"), fg="white", bg="#111827").pack()
        tk.Label(center, text="نظام خفيف وسريع للتحكم في المخزون", font=(FONT, 12),
                 fg="#9CA3AF", bg="#111827").pack(pady=6)

        right = tk.Frame(self, bg="white")
        right.pack(side="left", fill="both", expand=True)

        # إطار النموذج
        form = tk.Frame(right, bg="white")
        form.place(relx=0.5, rely=0.5, anchor="center")

        label(form, "مرحباً بعودتك", size=24, bold=True, bg="white").pack(anchor="e")
        label(form, "سجّل الدخول للوصول إلى لوحة التحكم", size=12,
              fg=COLORS["text_muted"], bg="white").pack(anchor="e", pady=(4, 22))

        self.username_entry = entry(form, width=32)
        self.username_entry.pack(anchor="e", pady=(0, 12), ipady=6)

        self.password_entry = tk.Entry(form, width=32, font=(FONT, 12),
                                       justify="right", show="•",
                                       relief="solid", bd=1, highlightthickness=1,
                                       highlightbackground=COLORS["border"], highlightcolor=COLORS["primary"],
                                       bg="white", fg=COLORS["text"], insertbackground=COLORS["text"])
        self.password_entry.pack(anchor="e", pady=(0, 18), ipady=6)

        button(form, "🔐 تسجيل الدخول", self.login, bg=COLORS["primary"], size=13,
               padx=20, pady=10).pack(anchor="e", fill="x")

        self.error = tk.Label(form, text="", fg=COLORS["danger"], bg="white", font=(FONT, 11))
        self.error.pack(anchor="e", pady=8)

        # ===== زر واتساب للدعم مباشرة تحت زر تسجيل الدخول =====
        support_frame = tk.Frame(form, bg="white")
        support_frame.pack(anchor="e", fill="x", pady=(5, 0))

        # أيقونة واتساب (يمكن استخدام صورة، لكننا نستخدم إيموجي مع لون)
        support_label = tk.Label(
            support_frame,
            text="📱 للدعم الفني عبر واتساب: 01553531373",
            font=(FONT, 12, "bold"),
            fg="#25D366",
            bg="white",
            cursor="hand2"
        )
        support_label.pack(anchor="e")
        support_label.bind("<Button-1>", lambda e: self.open_whatsapp())

        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus())
        self.password_entry.bind("<Return>", lambda e: self.login())

        # عرض معلومات التجربة في أسفل الصفحة (إذا كانت تجربة)
        self.show_trial_info(right)

    def open_whatsapp(self):
        """فتح رابط واتساب للدعم."""
        import webbrowser
        webbrowser.open("https://wa.me/201553531373")

    def show_trial_info(self, parent_frame):
        """عرض معلومات التجربة في أسفل صفحة الدخول"""
        if is_activated():
            return

        status = check_trial_status()
        if not status.get("valid", False) or status.get("tampered", False):
            msg = status.get("message", "النسخة التجريبية غير صالحة")
            color = "#EF4444"
        else:
            days_left = status.get("days_left", 0)
            msg = f"⏳ متبقي {days_left} يوم من أصل {TRIAL_DAYS} أيام تجريبية"
            color = "#22C55E" if days_left > 3 else "#F59E0B" if days_left > 1 else "#EF4444"

        info_frame = tk.Frame(parent_frame, bg="white")
        info_frame.place(relx=0.5, rely=0.90, anchor="center")
        tk.Label(info_frame, text=msg, font=(FONT, 11), fg=color, bg="white").pack()

    def login(self):
        if self.username_entry.get().strip() == "admin" and self.password_entry.get() == "admin123":
            self.error.configure(text="")
            self.controller.show_dashboard()
        else:
            self.error.configure(text="اسم المستخدم أو كلمة المرور غير صحيحة")
            self.password_entry.delete(0, "end")