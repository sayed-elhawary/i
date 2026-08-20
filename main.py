# main.py
import tkinter as tk
import os
import sys
from config import COLORS, initialize_data_folder, set_data_folder
from database import setup_database
from pages import ActivationPage, LoginPage, DashboardPage
from pages.items_management_page import ItemsManagementPage
from pages.suppliers_page import SuppliersPage
from pages.customers_page import CustomersPage
from pages.add_permission_page import AddPermissionPage
from pages.withdraw_permission_page import WithdrawPermissionPage
from pages.inventory_page import InventoryPage
from pages.item_movement_page import ItemMovementPage
from pages.report_page import ReportPage
from pages.items_statement_page import ItemsStatementPage
from pages.supplier_account_page import SupplierAccountPage
from pages.customer_account_page import CustomerAccountPage
from pages.license_status_page import LicenseStatusPage
from pages.expenses_page import ExpensesPage
from pages.returns_page import ReturnsPage
from auth import is_activated
from styles import style_treeview
from trial import check_trial_status, start_trial, get_trial_file

try:
    from PIL import Image, ImageTk
    _PIL_AVAILABLE = True
except Exception:
    _PIL_AVAILABLE = False

def _resource_path(filename):
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, filename)

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("نظام إدارة المخزون")
        self.configure(bg=COLORS["bg"])
        
        # ---- هذه الدالة كانت مفقودة ----
        self._configure_window()
        # ---------------------------------
        
        style_treeview()

        # ---- تحديد مجلد البيانات ----
        data_folder = initialize_data_folder(self)
        set_data_folder(data_folder)

        # ---- تعيين أيقونة النافذة ----
        self._set_window_icon()

        self.container = tk.Frame(self, bg=COLORS["bg"])
        self.container.pack(fill="both", expand=True)
        self.frames = {}

        # ---- إنشاء قاعدة البيانات ----
        setup_database()

        # ---- بدء النسخة التجريبية ----
        if not os.path.exists(get_trial_file()):
            start_trial()

        # ---- التحقق من العبث بالتاريخ ----
        trial_status = check_trial_status()
        if trial_status.get("tampered", False):
            self.show_tamper_warning()
            return

        # ---- التحقق من التفعيل ----
        if is_activated():
            self.show_login()
        else:
            self.show_activation()

    def _configure_window(self):
        """تكوين حجم ونافذة البرنامج"""
        try:
            self.state("zoomed")
        except Exception:
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            w, h = int(sw * 0.92), int(sh * 0.88)
            x, y = (sw - w) // 2, (sh - h) // 2
            self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(1000, 680)

    def _set_window_icon(self):
        """تحميل صورة logoo.png وتعيينها كأيقونة للنافذة."""
        icon_path = _resource_path("logoo.png")
        if not os.path.isfile(icon_path):
            return
        try:
            if _PIL_AVAILABLE:
                img = Image.open(icon_path).convert("RGBA")
                img = img.resize((64, 64), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
            else:
                photo = tk.PhotoImage(file=icon_path)
                if photo.width() > 128 or photo.height() > 128:
                    factor = max(1, max(photo.width(), photo.height()) // 64)
                    photo = photo.subsample(factor, factor)
            self.iconphoto(True, photo)
            self._icon_photo = photo
        except Exception:
            pass

    def _clear_container(self):
        for w in self.container.winfo_children():
            w.place_forget()

    def show_tamper_warning(self):
        self._clear_container()
        warn = tk.Label(
            self.container,
            text="⚠️ تم اكتشاف تغيير غير مصرح به في تاريخ النظام.\nيرجى تفعيل البرنامج أو الاتصال بالدعم.",
            font=("Arial", 16), fg="red", bg=COLORS["bg"]
        )
        warn.pack(expand=True)
        btn = tk.Button(
            self.container, text="الذهاب للتفعيل",
            command=self.show_activation,
            font=("Arial", 12), bg=COLORS["primary"], fg="white"
        )
        btn.pack(pady=20)

    def show_activation(self):
        self._clear_container()
        self.frames = {}
        activation = ActivationPage(self.container, self)
        activation.place(relwidth=1, relheight=1)
        self.frames["activation"] = activation

    def show_login(self):
        self._clear_container()
        self.frames = {}
        login = LoginPage(self.container, self)
        login.place(relwidth=1, relheight=1)
        self.frames["login"] = login

    def show_dashboard(self):
        self.show_frame(DashboardPage)

    def show_items_statement(self):
        self.show_frame(ItemsStatementPage)

    def show_supplier_account(self):
        self.show_frame(SupplierAccountPage)

    def show_customer_account(self):
        self.show_frame(CustomerAccountPage)

    def show_license_status(self):
        self.show_frame(LicenseStatusPage)

    def show_expenses(self):
        self.show_frame(ExpensesPage)

    def show_returns(self):
        self.show_frame(ReturnsPage)

    def logout(self):
        for f in list(self.frames.values()):
            f.destroy()
        self.frames = {}
        self.show_login()

    def show_frame(self, page_class):
        self._clear_container()
        if page_class not in self.frames:
            self.frames[page_class] = page_class(self.container, self)
        frame = self.frames[page_class]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.place(relwidth=1, relheight=1)
        frame.lift()

    def check_trial_limits_before_action(self):
        from auth import check_trial_limits_before_action
        return check_trial_limits_before_action()

    def open_data_folder(self):
        """فتح مجلد البيانات في مستكشف الملفات"""
        from config import get_data_folder
        try:
            folder = get_data_folder()
            if os.path.exists(folder):
                os.startfile(folder)
            else:
                tk.messagebox.showerror("خطأ", "مجلد البيانات غير موجود!")
        except Exception as e:
            tk.messagebox.showerror("خطأ", f"حدث خطأ: {e}")

if __name__ == "__main__":
    app = App()
    app.mainloop()