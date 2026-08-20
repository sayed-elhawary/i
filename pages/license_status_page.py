# pages/license_status_page.py
import tkinter as tk
from config import COLORS, FONT
from widgets import button
from trial import check_trial_status, check_trial_limits, is_activated, MAX_ITEMS_TRIAL, MAX_TRANSACTIONS_TRIAL

class LicenseStatusPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=COLORS["bg"])
        self.controller = controller
        self.setup_ui()

    def setup_ui(self):
        tk.Label(self, text="📋 حالة الترخيص", font=(FONT, 20, "bold"),
                 bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=30)

        self.info_frame = tk.Frame(self, bg="white", relief="solid", bd=1)
        self.info_frame.pack(pady=20, padx=30, fill="x")
        self.update_status()

        button(self, "رجوع", self.controller.show_dashboard,
               bg=COLORS["gray"], size=12, padx=30).pack(pady=25)

    def update_status(self):
        for w in self.info_frame.winfo_children():
            w.destroy()

        if is_activated():
            tk.Label(self.info_frame, text="✅ مفعل بشكل دائم",
                     font=(FONT, 16, "bold"), fg="#22C55E", bg="white").pack(pady=10)
            return

        status = check_trial_status()
        limits = check_trial_limits()

        tk.Label(self.info_frame, text=f"📌 الحالة: {status.get('message', '')}",
                 font=(FONT, 14), bg="white",
                 fg="#22C55E" if status.get('valid') else "#EF4444").pack(pady=5)

        if status.get('start_date'):
            tk.Label(self.info_frame, text=f"📅 تاريخ البدء: {status['start_date'][:10]}",
                     font=(FONT, 12), bg="white", fg="#6B7280").pack(pady=2)

        if status.get('days_left') is not None and status.get('days_left') != float('inf'):
            tk.Label(self.info_frame, text=f"⏳ الأيام المتبقية: {status['days_left']} يوم",
                     font=(FONT, 12), bg="white", fg="#3B82F6").pack(pady=2)

        tk.Label(self.info_frame, text=f"📦 الأصناف: {self.get_count('items')} / {MAX_ITEMS_TRIAL}",
                 font=(FONT, 12), bg="white", fg="#6B7280").pack(pady=2)
        tk.Label(self.info_frame, text=f"📊 المعاملات: {self.get_count('transactions')} / {MAX_TRANSACTIONS_TRIAL}",
                 font=(FONT, 12), bg="white", fg="#6B7280").pack(pady=2)

        if not limits.get('allowed', True):
            tk.Label(self.info_frame, text=f"⚠️ {limits.get('message', '')}",
                     font=(FONT, 12, "bold"), bg="white", fg="#EF4444").pack(pady=5)

    def get_count(self, table):
        try:
            import sqlite3
            conn = sqlite3.connect("inventory.db")
            cur = conn.cursor()
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            count = cur.fetchone()[0]
            conn.close()
            return count
        except:
            return 0