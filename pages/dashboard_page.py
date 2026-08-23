# pages/dashboard_page.py
import os
import sys
import tkinter as tk
from datetime import datetime

from config import COLORS, FONT, APP_VERSION
from database import db_connect

from pages.items_management_page import ItemsManagementPage
from pages.add_permission_page import AddPermissionPage
from pages.withdraw_permission_page import WithdrawPermissionPage
from pages.inventory_page import InventoryPage
from pages.item_movement_page import ItemMovementPage
from pages.suppliers_page import SuppliersPage
from pages.customers_page import CustomersPage
from pages.report_page import ReportPage
from pages.items_statement_page import ItemsStatementPage
from pages.supplier_account_page import SupplierAccountPage
from pages.customer_account_page import CustomerAccountPage
from pages.expenses_page import ExpensesPage
from pages.returns_page import ReturnsPage

# استيراد الصفحات الجديدة
from pages.wastage_page import WastagePage
from pages.adjustments_page import AdjustmentsPage
from pages.transfers_page import TransfersPage

from trial import check_trial_status, is_activated

try:
    from PIL import Image, ImageTk
    _PIL_AVAILABLE = True
except Exception:
    _PIL_AVAILABLE = False


# ============================================================================
# BRAND
# ============================================================================

APP_NAME = "حل سريع"
LOGO_FILENAME = "logoo.png"


def _resource_path(filename):
    """يحدد مسار الملف سواء كان البرنامج يعمل من الكود مباشرة أو بعد التجميع (PyInstaller)."""
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.abspath(
            os.path.join(os.path.dirname(os.path.dirname(__file__)))
        )
    return os.path.join(base, filename)


# ============================================================================
# PREMIUM DESIGN SYSTEM
# ============================================================================

BG = "#F5F7FA"
WHITE = "#FFFFFF"
SURFACE = "#F9FAFC"

SIDEBAR = "#111827"
SIDEBAR_2 = "#182235"
SIDEBAR_HOVER = "#202D42"
SIDEBAR_ACTIVE = "#263A55"
SIDEBAR_LINE = "#29364A"
SIDEBAR_TEXT = "#E5EAF2"
SIDEBAR_MUTED = "#8794A8"

TEXT_DARK = "#172033"
TEXT = "#344054"
TEXT_MUTED = "#7A8798"
TEXT_LIGHT = "#A0A9B7"

BORDER = "#E2E7EE"
BORDER_SOFT = "#EDF0F4"

BLUE = "#3B6EA8"
BLUE_HOVER = "#477DBB"
BLUE_LIGHT = "#EAF1F9"

GREEN = "#2F806C"
GREEN_LIGHT = "#E8F4F0"
ORANGE = "#B87932"
ORANGE_LIGHT = "#FAF0E4"
PURPLE = "#695D99"
PURPLE_LIGHT = "#F0EDF8"
RED = "#B85C5C"
RED_LIGHT = "#FAEDED"
CYAN = "#3E7F90"
CYAN_LIGHT = "#E9F3F5"

PROGRESS_BG = "#E8ECF1"

# ----------------------------------------------------------------------------
# ألوان أيقونات القائمة الجانبية (Sidebar Icon Accents)
# ----------------------------------------------------------------------------

ICON_BLUE = "#5B9BFF"
ICON_BLUE_BG = "#1B2A44"

ICON_GREEN = "#34D399"
ICON_GREEN_BG = "#123C31"

ICON_ORANGE = "#FBBF24"
ICON_ORANGE_BG = "#3A2F14"

ICON_PURPLE = "#B39DFF"
ICON_PURPLE_BG = "#281F42"

ICON_RED = "#FF7A7A"
ICON_RED_BG = "#3A1E22"

ICON_CYAN = "#4FD1E8"
ICON_CYAN_BG = "#123840"

ICON_PINK = "#F783C0"
ICON_PINK_BG = "#3A1F30"

ICON_YELLOW = "#FFD666"
ICON_YELLOW_BG = "#3A3114"

ICON_TEAL = "#5EEAD4"
ICON_TEAL_BG = "#123B36"

ICON_GOLD = "#F2C879"
ICON_GOLD_BG = "#3A2F14"

WEEKDAYS_AR = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def _font(size=10, weight="normal"):
    return (FONT, size, weight)


def _safe_float(value):
    try:
        return float(value or 0)
    except Exception:
        return 0.0


def _safe_int(value):
    try:
        return int(float(value or 0))
    except Exception:
        return 0


def _format_number(value, decimals=0):
    value = _safe_float(value)
    return f"{value:,.{decimals}f}" if decimals else f"{value:,.0f}"


def _greeting_text():
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "صباح الخير"
    if 12 <= hour < 18:
        return "مساء الخير"
    return "مساء النور"


def _weekday_ar():
    try:
        return WEEKDAYS_AR[datetime.now().weekday()]
    except Exception:
        return ""


# ============================================================================
# SMOOTH HOVER HELPERS
# ============================================================================

def _bind_hover(widget, normal, hover, recursive=False):
    def enter(_=None):
        try:
            widget.configure(bg=hover)
        except tk.TclError:
            pass

    def leave(_=None):
        try:
            widget.configure(bg=normal)
        except tk.TclError:
            pass

    widget.bind("<Enter>", enter)
    widget.bind("<Leave>", leave)

    if recursive:
        for child in widget.winfo_children():
            _bind_hover(child, normal, hover, recursive=True)


def _button(parent, text, command, *, bg=WHITE, fg=TEXT,
            active_bg=None, active_fg=None, padx=12, pady=7):
    active_bg = active_bg or bg
    active_fg = active_fg or fg

    button = tk.Button(
        parent,
        text=text,
        command=command,
        font=_font(9, "bold"),
        bg=bg,
        fg=fg,
        activebackground=active_bg,
        activeforeground=active_fg,
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=BORDER,
        cursor="hand2",
        padx=padx,
        pady=pady,
    )
    _bind_hover(button, bg, active_bg)
    return button


# ============================================================================
# SIDEBAR BUTTON
# ============================================================================

class SidebarButton(tk.Frame):
    """عنصر تنقل احترافي بأيقونة ملونة داخل شارة (Chip) مميزة، مع Hover هادئ وسلس بصرياً."""

    def __init__(self, parent, title, icon, command, active=False,
                 icon_color=None, icon_bg=None):
        self.normal_bg = SIDEBAR_ACTIVE if active else SIDEBAR
        self.hover_bg = SIDEBAR_HOVER
        self.active = active

        self.icon_color = icon_color or SIDEBAR_TEXT
        self.icon_bg = icon_bg or SIDEBAR_2

        super().__init__(
            parent,
            bg=self.normal_bg,
            height=43,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.pack_propagate(False)
        self._command = command

        self.indicator = tk.Frame(
            self,
            bg=self.icon_color if active else self.normal_bg,
            width=3,
        )
        self.indicator.pack(side="right", fill="y")

        chip_bg = self.icon_color if active else self.icon_bg

        self.icon_box = tk.Frame(
            self,
            bg=self.normal_bg,
            width=43,
        )
        self.icon_box.pack(side="right", fill="y")
        self.icon_box.pack_propagate(False)

        self.icon_chip = tk.Frame(
            self.icon_box,
            bg=chip_bg,
            width=30,
            height=30,
            highlightthickness=0,
        )
        self.icon_chip.place(relx=0.5, rely=0.5, anchor="center")
        self.icon_chip.pack_propagate(False)

        self.icon_label = tk.Label(
            self.icon_chip,
            text=icon,
            font=_font(13, "normal"),
            bg=chip_bg,
            fg=WHITE if active else self.icon_color,
        )
        self.icon_label.pack(expand=True)

        self.label = tk.Label(
            self,
            text=title,
            font=_font(9, "bold" if active else "normal"),
            bg=self.normal_bg,
            fg=WHITE if active else SIDEBAR_TEXT,
            anchor="e",
        )
        self.label.pack(side="right", fill="both", expand=True, padx=(10, 5))

        for widget in (self, self.icon_box, self.icon_chip, self.icon_label, self.label):
            widget.bind("<Button-1>", self._click)
            widget.bind("<Enter>", self._hover_enter)
            widget.bind("<Leave>", self._hover_leave)

    def _hover_enter(self, _=None):
        if self.active:
            return
        for widget in (self, self.icon_box, self.label):
            try:
                widget.configure(bg=self.hover_bg)
            except tk.TclError:
                pass

    def _hover_leave(self, _=None):
        if self.active:
            return
        for widget in (self, self.icon_box, self.label):
            try:
                widget.configure(bg=self.normal_bg)
            except tk.TclError:
                pass

    def _click(self, _=None):
        self._command()


# ============================================================================
# KPI CARD
# ============================================================================

class KpiCard(tk.Frame):
    """بطاقة مؤشر أداء بحواف تتوهج بلون العنصر عند المرور بالماوس (Hover)."""

    def __init__(self, parent, title, value, subtitle, icon, accent, icon_bg):
        super().__init__(
            parent,
            bg=WHITE,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            cursor="hand2",
        )
        self._accent = accent

        self._top_bar = tk.Frame(self, bg=accent, height=3)
        self._top_bar.pack(fill="x")

        body = tk.Frame(self, bg=WHITE)
        body.pack(fill="both", expand=True, padx=16, pady=14)

        icon_box = tk.Frame(body, bg=icon_bg, width=46, height=46)
        icon_box.pack(side="right", anchor="n")
        icon_box.pack_propagate(False)

        tk.Label(
            icon_box,
            text=icon,
            font=_font(18, "normal"),
            bg=icon_bg,
            fg=accent,
        ).pack(expand=True)

        text = tk.Frame(body, bg=WHITE)
        text.pack(side="right", fill="both", expand=True, padx=(0, 12))

        tk.Label(
            text, text=title, font=_font(8),
            bg=WHITE, fg=TEXT_MUTED, anchor="e"
        ).pack(fill="x")

        tk.Label(
            text, text=value, font=_font(19, "bold"),
            bg=WHITE, fg=TEXT_DARK, anchor="e"
        ).pack(fill="x", pady=(3, 0))

        tk.Label(
            text, text=subtitle, font=_font(7),
            bg=WHITE, fg=TEXT_LIGHT, anchor="e"
        ).pack(fill="x", pady=(2, 0))

        for widget in (self, body, icon_box, text):
            widget.bind("<Enter>", self._hover_enter)
            widget.bind("<Leave>", self._hover_leave)

    def _hover_enter(self, _=None):
        try:
            self.configure(highlightbackground=self._accent, highlightthickness=1)
        except tk.TclError:
            pass

    def _hover_leave(self, _=None):
        try:
            self.configure(highlightbackground=BORDER, highlightthickness=1)
        except tk.TclError:
            pass


# ============================================================================
# QUICK ACTION (kept for potential reuse, but removed from dashboard)
# ============================================================================

class QuickAction(tk.Frame):
    """بطاقة وصول سريع بأيقونة ناعمة (Soft Chip) منسجمة مع هوية النظام اللونية."""

    def __init__(self, parent, title, description, icon, accent, icon_bg, command):
        super().__init__(
            parent,
            bg=WHITE,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            cursor="hand2",
        )
        self.command = command
        self.normal_bg = WHITE
        self.hover_bg = "#F7F9FC"
        self._accent = accent

        icon_box = tk.Frame(self, bg=icon_bg, width=42, height=42)
        icon_box.pack(side="right", padx=13, pady=12)
        icon_box.pack_propagate(False)

        tk.Label(
            icon_box, text=icon, font=_font(16, "normal"),
            bg=icon_bg, fg=accent
        ).pack(expand=True)

        text = tk.Frame(self, bg=WHITE)
        text.pack(side="right", fill="both", expand=True, pady=10, padx=(0, 8))

        tk.Label(
            text, text=title, font=_font(9, "bold"),
            bg=WHITE, fg=TEXT_DARK, anchor="e"
        ).pack(fill="x")

        tk.Label(
            text, text=description, font=_font(7),
            bg=WHITE, fg=TEXT_MUTED, anchor="e"
        ).pack(fill="x", pady=(3, 0))

        for widget in (self, text):
            widget.bind("<Button-1>", self._click)
            widget.bind("<Enter>", self._hover_enter)
            widget.bind("<Leave>", self._hover_leave)

    def _click(self, _=None):
        self.command()

    def _hover_enter(self, _=None):
        self.configure(bg=self.hover_bg, highlightbackground=self._accent)
        for child in self.winfo_children():
            if isinstance(child, tk.Frame) and child.winfo_width() > 50:
                child.configure(bg=self.hover_bg)
                for sub in child.winfo_children():
                    try:
                        sub.configure(bg=self.hover_bg)
                    except tk.TclError:
                        pass

    def _hover_leave(self, _=None):
        self.configure(bg=WHITE, highlightbackground=BORDER)
        for child in self.winfo_children():
            if isinstance(child, tk.Frame) and child.winfo_width() > 50:
                child.configure(bg=WHITE)
                for sub in child.winfo_children():
                    try:
                        sub.configure(bg=WHITE)
                    except tk.TclError:
                        pass


# ============================================================================
# DASHBOARD
# ============================================================================

class DashboardPage(tk.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG)
        self.controller = controller
        self._stats = self._get_stats()
        self._logo_photo = None

        self._build_layout()
        self._build_sidebar()
        self._build_main_header()
        self._build_scroll_area()
        self._build_dashboard_content()

    def _build_layout(self):
        self.sidebar = tk.Frame(self, bg=SIDEBAR, width=255)
        self.sidebar.pack(side="right", fill="y")
        self.sidebar.pack_propagate(False)

        self.main = tk.Frame(self, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)

    # ------------------------------------------------------------------------
    # Logo
    # ------------------------------------------------------------------------

    def _load_logo_photo(self, size=48):
        """يحاول تحميل شعار البرنامج (logoo.png) وتصغيره ليتناسب مع السايدبار."""
        path = _resource_path(LOGO_FILENAME)

        if not os.path.isfile(path):
            return None

        try:
            if _PIL_AVAILABLE:
                image = Image.open(path).convert("RGBA")
                image = image.resize((size, size), Image.LANCZOS)
                photo = ImageTk.PhotoImage(image)
            else:
                photo = tk.PhotoImage(file=path)
                largest = max(photo.width(), photo.height())
                factor = max(1, largest // size)
                if factor > 1:
                    photo = photo.subsample(factor, factor)
            return photo
        except Exception:
            return None

    # ------------------------------------------------------------------------
    # Sidebar
    # ------------------------------------------------------------------------

    def _build_sidebar(self):
        # ---------------------------------------------------------------
        # الشعار (ثابت أعلى السايدبار - لا يتحرك مع السكرول)
        # ---------------------------------------------------------------
        brand = tk.Frame(self.sidebar, bg=SIDEBAR, height=94)
        brand.pack(fill="x", side="top")
        brand.pack_propagate(False)

        logo = tk.Frame(brand, bg=SIDEBAR, width=48, height=48)
        logo.pack(side="right", padx=(18, 13), pady=19)
        logo.pack_propagate(False)

        self._logo_photo = self._load_logo_photo(size=48)

        if self._logo_photo is not None:
            tk.Label(
                logo, image=self._logo_photo, bg=SIDEBAR, bd=0
            ).pack(expand=True)
        else:
            logo.configure(bg=BLUE)
            tk.Label(
                logo, text="ح", font=_font(21, "bold"),
                bg=BLUE, fg=WHITE
            ).pack(expand=True)

        brand_text = tk.Frame(brand, bg=SIDEBAR)
        brand_text.pack(side="right", fill="both", expand=True, pady=17)

        tk.Label(
            brand_text, text=APP_NAME, font=_font(16, "bold"),
            bg=SIDEBAR, fg=WHITE, anchor="e"
        ).pack(fill="x")

        tk.Label(
            brand_text, text="إدارة المخزون والمبيعات",
            font=_font(8), bg=SIDEBAR,
            fg=SIDEBAR_MUTED, anchor="e"
        ).pack(fill="x", pady=(3, 0))

        tk.Frame(
            self.sidebar, bg=SIDEBAR_LINE, height=1
        ).pack(fill="x", padx=16, side="top")

        # ---------------------------------------------------------------
        # الجزء السفلي الثابت (الحالة + تسجيل الخروج) - يُبنى ويُثبّت
        # أولاً بحيث تأخذ منطقة السكرول ما تبقى من المساحة بينهما.
        # ---------------------------------------------------------------
        bottom = tk.Frame(self.sidebar, bg=SIDEBAR)
        bottom.pack(fill="x", side="bottom", padx=10, pady=11)

        tk.Frame(
            bottom, bg=SIDEBAR_LINE, height=1
        ).pack(fill="x", pady=(0, 9))

        status = tk.Frame(bottom, bg=SIDEBAR_2, height=58)
        status.pack(fill="x")
        status.pack_propagate(False)

        tk.Frame(status, bg=GREEN, width=4).pack(side="right", fill="y")

        status_text = tk.Frame(status, bg=SIDEBAR_2)
        status_text.pack(side="right", fill="both", expand=True, padx=11)

        tk.Label(
            status_text, text="حالة النظام", font=_font(8),
            bg=SIDEBAR_2, fg=SIDEBAR_MUTED, anchor="e"
        ).pack(fill="x", pady=(8, 0))

        tk.Label(
            status_text, text="● النظام يعمل بشكل طبيعي",
            font=_font(8, "bold"), bg=SIDEBAR_2,
            fg="#91D3BD", anchor="e"
        ).pack(fill="x", pady=(2, 0))

        logout = tk.Button(
            bottom,
            text="تسجيل الخروج",
            command=self.controller.logout,
            font=_font(9, "bold"),
            bg=SIDEBAR,
            fg=SIDEBAR_TEXT,
            activebackground=SIDEBAR_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            highlightthickness=0,
            cursor="hand2",
            pady=7,
        )
        logout.pack(fill="x", pady=(7, 0))
        _bind_hover(logout, SIDEBAR, SIDEBAR_HOVER)

        # ---------------------------------------------------------------
        # منطقة التنقل القابلة للسكرول (بين الشعار والجزء السفلي الثابت)
        # ---------------------------------------------------------------
        nav_wrapper = tk.Frame(self.sidebar, bg=SIDEBAR)
        nav_wrapper.pack(fill="both", expand=True, side="top")

        self.side_scrollbar = tk.Scrollbar(
            nav_wrapper,
            orient="vertical",
            width=7,
            relief="flat",
            bd=0,
            highlightthickness=0,
            troughcolor=SIDEBAR,
            activebackground=SIDEBAR_HOVER,
        )
        self.side_scrollbar.pack(side="left", fill="y")

        self.side_canvas = tk.Canvas(
            nav_wrapper, bg=SIDEBAR, highlightthickness=0, bd=0
        )
        self.side_canvas.pack(side="right", fill="both", expand=True)

        self.side_canvas.configure(yscrollcommand=self.side_scrollbar.set)
        self.side_scrollbar.configure(command=self.side_canvas.yview)

        nav = tk.Frame(self.side_canvas, bg=SIDEBAR)

        self._side_window = self.side_canvas.create_window(
            (0, 0), window=nav, anchor="ne"
        )

        nav.bind(
            "<Configure>",
            lambda e: self.side_canvas.configure(
                scrollregion=self.side_canvas.bbox("all")
            ),
        )
        self.side_canvas.bind("<Configure>", self._resize_side_frame)
        self.side_canvas.bind("<Enter>", self._bind_side_mousewheel)
        self.side_canvas.bind("<Leave>", self._unbind_side_mousewheel)

        # الرئيسية
        self._sidebar_section(nav, "الرئيسية")
        self._side(
            nav, "لوحة التحكم", "🏠", self._noop, active=True,
            icon_color=ICON_BLUE, icon_bg=ICON_BLUE_BG,
        )

        # المخزون
        self._sidebar_section(nav, "المخزون")
        self._side(
            nav, "الأصناف", "📦", self.open_items,
            icon_color=ICON_ORANGE, icon_bg=ICON_ORANGE_BG,
        )
        self._side(
            nav, "المخزون الحالي", "🗃", self.open_inventory,
            icon_color=ICON_CYAN, icon_bg=ICON_CYAN_BG,
        )
        self._side(
            nav, "إذن إضافة", "➕", self.open_add,
            icon_color=ICON_GREEN, icon_bg=ICON_GREEN_BG,
        )
        self._side(
            nav, "إذن صرف", "📤", self.open_withdraw,
            icon_color=ICON_RED, icon_bg=ICON_RED_BG,
        )
        self._side(
            nav, "حركة الأصناف", "🔄", self.open_movement,
            icon_color=ICON_PURPLE, icon_bg=ICON_PURPLE_BG,
        )
        self._side(
            nav, "كشف الأصناف", "📄", self.open_statement,
            icon_color=ICON_TEAL, icon_bg=ICON_TEAL_BG,
        )
        self._side(
            nav, "الجرد", "🧮", self.open_inventory,
            icon_color=ICON_YELLOW, icon_bg=ICON_YELLOW_BG,
        )

        # إضافة الصفحات الجديدة (الهالك، التسوية، التحويل)
        self._side(
            nav, "الهالك", "💔", self.open_wastage,
            icon_color=ICON_RED, icon_bg=ICON_RED_BG,
        )
        self._side(
            nav, "تسوية الكميات", "⚖️", self.open_adjustments,
            icon_color=ICON_ORANGE, icon_bg=ICON_ORANGE_BG,
        )
        self._side(
            nav, "تحويل لمخزن فرعي", "📦➡️", self.open_transfers,
            icon_color=ICON_CYAN, icon_bg=ICON_CYAN_BG,
        )

        # الحسابات
        self._sidebar_section(nav, "الحسابات")
        self._side(
            nav, "الموردون", "🚚", self.open_suppliers,
            icon_color=ICON_ORANGE, icon_bg=ICON_ORANGE_BG,
        )
        self._side(
            nav, "كشف حساب الموردين", "🧾", self.open_supplier_account,
            icon_color=ICON_CYAN, icon_bg=ICON_CYAN_BG,
        )
        self._side(
            nav, "العملاء", "👥", self.open_customers,
            icon_color=ICON_PURPLE, icon_bg=ICON_PURPLE_BG,
        )
        self._side(
            nav, "كشف حساب العملاء", "🧾", self.open_customer_account,
            icon_color=ICON_PINK, icon_bg=ICON_PINK_BG,
        )

        # الإدارة والتقارير
        self._sidebar_section(nav, "الإدارة والتقارير")
        self._side(
            nav, "التقرير المالي", "📈", self.open_report,
            icon_color=ICON_GREEN, icon_bg=ICON_GREEN_BG,
        )
        self._side(
            nav, "المصروفات", "💸", self.open_expenses,
            icon_color=ICON_RED, icon_bg=ICON_RED_BG,
        )
        self._side(
            nav, "المرتجعات", "↩", self.open_returns,
            icon_color=ICON_YELLOW, icon_bg=ICON_YELLOW_BG,
        )

        # الإعدادات والترخيص - متاح دائمًا وليس فقط عند قفل النظام
        self._sidebar_section(nav, "الإعدادات")
        self._side(
            nav, "الترخيص / التفعيل", "🔑", self.open_license,
            icon_color=ICON_GOLD, icon_bg=ICON_GOLD_BG,
        )

        # مساحة سفلية صغيرة داخل منطقة السكرول حتى لا يلتصق آخر عنصر بالحافة
        tk.Frame(nav, bg=SIDEBAR, height=8).pack(fill="x")

    def _resize_side_frame(self, event):
        # نبقي عرض الإطار الداخلي مساويًا لعرض الكانفاس الظاهر
        self.side_canvas.itemconfig(self._side_window, width=event.width)
        # مع الحفاظ على المحاذاة لليمين (RTL) عبر إعادة ضبط موضع النافذة
        self.side_canvas.coords(self._side_window, event.width, 0)

    def _bind_side_mousewheel(self, _=None):
        self.side_canvas.bind_all("<MouseWheel>", self._on_side_mousewheel)
        self.side_canvas.bind_all("<Button-4>", self._on_side_mousewheel)
        self.side_canvas.bind_all("<Button-5>", self._on_side_mousewheel)

    def _unbind_side_mousewheel(self, _=None):
        self.side_canvas.unbind_all("<MouseWheel>")
        self.side_canvas.unbind_all("<Button-4>")
        self.side_canvas.unbind_all("<Button-5>")

    def _on_side_mousewheel(self, event):
        if getattr(event, "num", None) == 4:
            self.side_canvas.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5:
            self.side_canvas.yview_scroll(3, "units")
        else:
            self.side_canvas.yview_scroll(
                int(-1 * (event.delta / 120) * 3), "units"
            )

    def _sidebar_section(self, parent, title):
        tk.Label(
            parent, text=title, font=_font(8, "bold"),
            bg=SIDEBAR, fg="#6F7E94", anchor="e"
        ).pack(fill="x", padx=19, pady=(9, 4))

    def _side(self, parent, title, icon, command, active=False,
              icon_color=None, icon_bg=None):
        SidebarButton(
            parent, title, icon, command, active=active,
            icon_color=icon_color, icon_bg=icon_bg,
        ).pack(fill="x", padx=9, pady=1)

    # ------------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------------

    def _build_main_header(self):
        header = tk.Frame(
            self.main, bg=WHITE, height=76,
            highlightbackground=BORDER, highlightthickness=1
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        controls = tk.Frame(header, bg=WHITE)
        controls.pack(side="left", fill="y", padx=21)

        license_btn = _button(
            controls,
            "الترخيص",
            self.open_license,
            bg=WHITE,
            fg=TEXT,
            active_bg=BG,
            padx=13,
            pady=6,
        )
        license_btn.pack(side="left", pady=18, padx=(0, 8))

        user_box = tk.Frame(
            controls, bg=BLUE_LIGHT, width=42, height=42
        )
        user_box.pack(side="left", pady=17)
        user_box.pack_propagate(False)

        tk.Label(
            user_box, text="ح", font=_font(13, "bold"),
            bg=BLUE_LIGHT, fg=BLUE
        ).pack(expand=True)

        title = tk.Frame(header, bg=WHITE)
        title.pack(side="right", fill="y", padx=27)

        tk.Label(
            title, text="لوحة التحكم", font=_font(18, "bold"),
            bg=WHITE, fg=TEXT_DARK, anchor="e"
        ).pack(anchor="e", pady=(11, 0))

        tk.Label(
            title,
            text=f"{APP_NAME}  •  الإصدار {APP_VERSION}",
            font=_font(8), bg=WHITE, fg=TEXT_MUTED, anchor="e"
        ).pack(anchor="e", pady=(2, 0))

        self._show_trial_badge(header)

    def _show_trial_badge(self, parent):
        if is_activated():
            return

        status = check_trial_status()

        if not status.get("valid", False) or status.get("tampered", False):
            message = "النسخة التجريبية غير صالحة"
            color, bg = RED, RED_LIGHT
        else:
            days_left = status.get("days_left", 0)
            message = f"متبقي {days_left} يوم"
            color = GREEN if days_left > 3 else ORANGE if days_left > 1 else RED
            bg = (
                GREEN_LIGHT if days_left > 3
                else ORANGE_LIGHT if days_left > 1
                else RED_LIGHT
            )

        badge = tk.Frame(parent, bg=bg, cursor="hand2")
        badge.pack(side="left", padx=14, pady=20)

        dot = tk.Label(
            badge, text="●", font=_font(8, "bold"),
            bg=bg, fg=color
        )
        dot.pack(side="right", padx=(8, 2), pady=5)

        msg = tk.Label(
            badge, text=message, font=_font(8, "bold"),
            bg=bg, fg=color
        )
        msg.pack(side="right", padx=(0, 9), pady=5)

        # يسمح بالضغط على الشارة نفسها للدخول مباشرة لصفحة الترخيص/التفعيل
        for widget in (badge, dot, msg):
            widget.bind("<Button-1>", lambda _e: self.open_license())

    # ------------------------------------------------------------------------
    # Scroll
    # ------------------------------------------------------------------------

    def _build_scroll_area(self):
        wrapper = tk.Frame(self.main, bg=BG)
        wrapper.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            wrapper, bg=BG, highlightthickness=0, bd=0
        )

        self.scrollbar = tk.Scrollbar(
            wrapper,
            orient="vertical",
            command=self.canvas.yview,
            width=8,
            relief="flat",
            bd=0,
            highlightthickness=0,
            troughcolor=BG,
            activebackground="#B8C2D0",
        )
        self.scrollbar.pack(side="left", fill="y")
        self.canvas.pack(side="right", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scroll_frame = tk.Frame(self.canvas, bg=BG)

        self._window = self.canvas.create_window(
            (0, 0), window=self.scroll_frame, anchor="nw"
        )

        self.scroll_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            ),
        )
        self.canvas.bind("<Configure>", self._resize_scroll_frame)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _resize_scroll_frame(self, event):
        self.canvas.itemconfig(self._window, width=event.width)

    def _bind_mousewheel(self, _=None):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _unbind_mousewheel(self, _=None):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        if getattr(event, "num", None) == 4:
            self.canvas.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5:
            self.canvas.yview_scroll(3, "units")
        else:
            self.canvas.yview_scroll(
                int(-1 * (event.delta / 120) * 3), "units"
            )

    # ------------------------------------------------------------------------
    # Content
    # ------------------------------------------------------------------------

    def _build_dashboard_content(self):
        self._build_welcome()
        self._build_kpis()
        self._build_main_insights()
        self._build_bottom_section()
        # Quick actions removed as requested
        self._build_footer()

    def _build_welcome(self):
        wrapper = tk.Frame(
            self.scroll_frame, bg=WHITE,
            highlightbackground=BORDER, highlightthickness=1
        )
        wrapper.pack(fill="x", padx=28, pady=(22, 12))

        tk.Frame(wrapper, bg=BLUE, height=3).pack(fill="x")

        inner = tk.Frame(wrapper, bg=WHITE)
        inner.pack(fill="x", padx=20, pady=16)

        badge = tk.Frame(inner, bg=BLUE_LIGHT, width=54, height=54)
        badge.pack(side="right", padx=(0, 14))
        badge.pack_propagate(False)

        tk.Label(
            badge, text="👋", font=_font(21, "normal"),
            bg=BLUE_LIGHT, fg=BLUE
        ).pack(expand=True)

        text = tk.Frame(inner, bg=WHITE)
        text.pack(side="right", fill="both", expand=True)

        tk.Label(
            text, text=f"{_greeting_text()}، مرحبًا بك في {APP_NAME}",
            font=_font(19, "bold"),
            bg=WHITE, fg=TEXT_DARK, anchor="e"
        ).pack(anchor="e")

        tk.Label(
            text,
            text="نظرة واضحة وسريعة على المخزون والحسابات والعمليات اليومية.",
            font=_font(9), bg=WHITE, fg=TEXT_MUTED, anchor="e"
        ).pack(anchor="e", pady=(4, 0))

        date_box = tk.Frame(
            inner, bg=SURFACE,
            highlightbackground=BORDER_SOFT, highlightthickness=1
        )
        date_box.pack(side="left", pady=5)

        date_inner = tk.Frame(date_box, bg=SURFACE)
        date_inner.pack(padx=14, pady=9)

        tk.Label(
            date_inner, text="📅", font=_font(11, "normal"),
            bg=SURFACE, fg=BLUE
        ).pack(side="right", padx=(6, 0))

        weekday = _weekday_ar()
        date_text = datetime.now().strftime("%Y/%m/%d")
        label_text = f"{weekday}  {date_text}" if weekday else date_text

        tk.Label(
            date_inner, text=label_text,
            font=_font(9, "bold"), bg=SURFACE, fg=TEXT
        ).pack(side="right", padx=(6, 0))

    def _build_kpis(self):
        section = tk.Frame(self.scroll_frame, bg=BG)
        section.pack(fill="x", padx=23, pady=(2, 10))

        cards = [
            ("إجمالي الأصناف", _format_number(self._stats["items_count"]),
             "الأصناف المسجلة بالنظام", "📦", BLUE, BLUE_LIGHT),
            ("قيمة المخزون", _format_number(self._stats["stock_value"], 2),
             "حسب سعر الشراء", "💰", CYAN, CYAN_LIGHT),
            ("الموردون", _format_number(self._stats["suppliers_count"]),
             "إجمالي الموردين", "🚚", GREEN, GREEN_LIGHT),
            ("العملاء", _format_number(self._stats["customers_count"]),
             "إجمالي العملاء", "👥", PURPLE, PURPLE_LIGHT),
            ("هامش الربح", f"{self._stats['avg_margin']:.1f}%",
             "متوسط هامش الربح", "📊", ORANGE, ORANGE_LIGHT),
        ]

        for i in range(5):
            section.grid_columnconfigure(i, weight=1, uniform="kpi")

        for index, data in enumerate(cards):
            KpiCard(section, *data).grid(
                row=0, column=4 - index,
                sticky="nsew", padx=5, pady=4, ipady=2
            )

    def _build_main_insights(self):
        section = tk.Frame(self.scroll_frame, bg=BG)
        section.pack(fill="x", padx=28, pady=(2, 10))
        section.grid_columnconfigure(0, weight=3)
        section.grid_columnconfigure(1, weight=2)

        chart_card = tk.Frame(
            section, bg=WHITE,
            highlightbackground=BORDER, highlightthickness=1
        )
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self._section_header(
            chart_card,
            "ملخص المخزون",
            "قراءة سريعة لحجم الأرصدة والقيمة الحالية",
        )

        chart_body = tk.Frame(chart_card, bg=WHITE)
        chart_body.pack(fill="both", expand=True, padx=17, pady=(0, 17))

        summary = tk.Frame(chart_body, bg=WHITE)
        summary.pack(fill="x", pady=(0, 8))

        self._mini_metric(
            summary, "قيمة المخزون",
            _format_number(self._stats["stock_value"], 2), BLUE
        ).pack(side="right", fill="x", expand=True, padx=4)

        self._mini_metric(
            summary, "عدد الوحدات",
            _format_number(self._stats["total_balance"], 2), GREEN
        ).pack(side="right", fill="x", expand=True, padx=4)

        self._mini_metric(
            summary, "الربح التقديري",
            _format_number(self._stats["total_profit"], 2), PURPLE
        ).pack(side="right", fill="x", expand=True, padx=4)

        chart = tk.Canvas(
            chart_body, height=175, bg=WHITE, highlightthickness=0
        )
        chart.pack(fill="x", pady=(2, 0))
        self._draw_inventory_chart(chart)

        alerts_card = tk.Frame(
            section, bg=WHITE,
            highlightbackground=BORDER, highlightthickness=1
        )
        alerts_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self._section_header(
            alerts_card,
            "تنبيهات مهمة",
            "أصناف تحتاج إلى مراجعة",
        )

        alerts_body = tk.Frame(alerts_card, bg=WHITE)
        alerts_body.pack(fill="both", expand=True, padx=17, pady=(0, 17))

        alerts = self._stats["alerts"]
        if not alerts:
            self._alert_row(
                alerts_body,
                "المخزون بحالة جيدة",
                "لا توجد تنبيهات حرجة حاليًا",
                GREEN, GREEN_LIGHT, "✓",
            )
        else:
            for alert in alerts[:5]:
                self._alert_row(
                    alerts_body,
                    alert["name"], alert["message"],
                    alert["color"], alert["bg"], alert["icon"],
                )

    def _section_header(self, parent, title, subtitle):
        header = tk.Frame(parent, bg=WHITE)
        header.pack(fill="x", padx=17, pady=(15, 12))

        tk.Label(
            header, text=title, font=_font(12, "bold"),
            bg=WHITE, fg=TEXT_DARK, anchor="e"
        ).pack(side="right")

        tk.Label(
            header, text=subtitle, font=_font(7),
            bg=WHITE, fg=TEXT_MUTED, anchor="e"
        ).pack(side="right", padx=11)

    def _mini_metric(self, parent, title, value, accent):
        box = tk.Frame(
            parent, bg=SURFACE,
            highlightbackground=BORDER_SOFT, highlightthickness=1
        )

        tk.Label(
            box, text=title, font=_font(7),
            bg=SURFACE, fg=TEXT_MUTED, anchor="e"
        ).pack(fill="x", padx=10, pady=(7, 0))

        tk.Label(
            box, text=value, font=_font(11, "bold"),
            bg=SURFACE, fg=accent, anchor="e"
        ).pack(fill="x", padx=10, pady=(2, 7))

        return box

    def _draw_inventory_chart(self, canvas):
        canvas.delete("all")
        width = max(canvas.winfo_width(), 520)

        for y in (25, 65, 105, 145):
            canvas.create_line(
                20, y, width - 20, y,
                fill=BORDER_SOFT, width=1
            )

        balances = self._stats.get("balance_points", [])

        if not balances:
            canvas.create_text(
                width / 2, 85,
                text="لا توجد بيانات كافية لعرض الرسم",
                font=_font(9), fill=TEXT_MUTED
            )
            return

        max_value = max(balances) if max(balances) > 0 else 1
        count = len(balances)
        left, right = 32, width - 32
        usable = max(right - left, 100)

        bar_width = min(42, max(17, usable / max(count * 1.7, 1)))
        gap = max(10, (usable - (bar_width * count)) / max(count - 1, 1))

        x = left
        for index, value in enumerate(balances):
            bar_height = max(7, (value / max_value) * 105)
            y1, y2 = 140 - bar_height, 140

            canvas.create_rectangle(
                x, y1, x + bar_width, y2,
                fill=BLUE if index % 2 == 0 else CYAN,
                outline=""
            )
            canvas.create_text(
                x + bar_width / 2, y1 - 9,
                text=_format_number(value),
                font=_font(7, "bold"), fill=TEXT_MUTED
            )
            canvas.create_text(
                x + bar_width / 2, 156,
                text=str(index + 1),
                font=_font(7), fill=TEXT_MUTED
            )
            x += bar_width + gap

    def _alert_row(self, parent, title, message, color, bg, icon):
        row = tk.Frame(
            parent, bg=WHITE,
            highlightbackground=BORDER_SOFT, highlightthickness=1
        )
        row.pack(fill="x", pady=4)

        icon_box = tk.Frame(row, bg=bg, width=36, height=36)
        icon_box.pack(side="right", padx=9, pady=8)
        icon_box.pack_propagate(False)

        tk.Label(
            icon_box, text=icon, font=_font(12, "bold"),
            bg=bg, fg=color
        ).pack(expand=True)

        text = tk.Frame(row, bg=WHITE)
        text.pack(side="right", fill="both", expand=True, pady=7)

        tk.Label(
            text, text=title, font=_font(8, "bold"),
            bg=WHITE, fg=TEXT_DARK, anchor="e"
        ).pack(fill="x")

        tk.Label(
            text, text=message, font=_font(7),
            bg=WHITE, fg=TEXT_MUTED, anchor="e"
        ).pack(fill="x", pady=(2, 0))

    # ------------------------------------------------------------------------
    # Bottom Section (Financial only, removed top items)
    # ------------------------------------------------------------------------

    def _build_bottom_section(self):
        section = tk.Frame(self.scroll_frame, bg=BG)
        section.pack(fill="x", padx=28, pady=(0, 10))

        # Single column: financial performance
        financial = tk.Frame(
            section, bg=WHITE,
            highlightbackground=BORDER, highlightthickness=1
        )
        financial.pack(fill="x", padx=0)

        self._section_header(
            financial, "الأداء المالي", "ملخص الربحية الحالية"
        )

        body = tk.Frame(financial, bg=WHITE)
        body.pack(fill="both", expand=True, padx=17, pady=(0, 17))

        margin = max(0.0, min(100.0, self._stats["avg_margin"]))

        circle = tk.Canvas(
            body, width=132, height=132,
            bg=WHITE, highlightthickness=0
        )
        circle.pack(side="right", padx=(0, 12))
        self._draw_margin_circle(circle, margin)

        values = tk.Frame(body, bg=WHITE)
        values.pack(side="right", fill="both", expand=True)

        self._financial_row(
            values, "إجمالي الربح التقديري",
            _format_number(self._stats["total_profit"], 2), GREEN
        )
        self._financial_row(
            values, "متوسط هامش الربح", f"{margin:.1f}%", BLUE
        )
        self._financial_row(
            values, "قيمة المخزون",
            _format_number(self._stats["stock_value"], 2), PURPLE
        )

    def _financial_row(self, parent, title, value, accent):
        row = tk.Frame(parent, bg=WHITE)
        row.pack(fill="x", pady=5)

        tk.Frame(
            row, bg=accent, width=6, height=6
        ).pack(side="right", padx=(0, 7), pady=7)

        tk.Label(
            row, text=title, font=_font(8),
            bg=WHITE, fg=TEXT_MUTED, anchor="e"
        ).pack(side="right")

        tk.Label(
            row, text=value, font=_font(9, "bold"),
            bg=WHITE, fg=accent, anchor="w"
        ).pack(side="left", padx=(3, 0))

        tk.Frame(
            row, bg=BORDER_SOFT, height=1
        ).pack(side="bottom", fill="x", pady=(6, 0))

    def _draw_margin_circle(self, canvas, margin):
        canvas.delete("all")

        color = GREEN if margin >= 30 else ORANGE if margin >= 15 else RED

        canvas.create_oval(
            12, 12, 120, 120,
            outline=PROGRESS_BG, width=11
        )

        extent = -(margin / 100.0) * 360
        if extent:
            canvas.create_arc(
                12, 12, 120, 120,
                start=90, extent=extent,
                style="arc", outline=color, width=11
            )

        canvas.create_text(
            66, 55, text=f"{margin:.1f}%",
            font=_font(17, "bold"), fill=TEXT_DARK
        )
        canvas.create_text(
            66, 77, text="هامش الربح",
            font=_font(7), fill=TEXT_MUTED
        )

    def _build_footer(self):
        tk.Frame(
            self.scroll_frame, bg=BORDER, height=1
        ).pack(fill="x", padx=28, pady=(7, 0))

        footer = tk.Frame(self.scroll_frame, bg=BG)
        footer.pack(fill="x", padx=28, pady=(9, 20))

        tk.Label(
            footer,
            text=f"{APP_NAME}  •  الإصدار {APP_VERSION}",
            font=_font(7), bg=BG, fg=TEXT_MUTED, anchor="e"
        ).pack(side="right")

        tk.Label(
            footer,
            text="واجهة عربية RTL  •  تصميم احترافي وسريع",
            font=_font(7), bg=BG, fg=TEXT_MUTED, anchor="w"
        ).pack(side="left")

    # ------------------------------------------------------------------------
    # Database / Statistics
    # ------------------------------------------------------------------------

    def _get_stats(self):
        stats = {
            "items_count": 0,
            "suppliers_count": 0,
            "customers_count": 0,
            "avg_margin": 0.0,
            "total_profit": 0.0,
            "stock_value": 0.0,
            "total_balance": 0.0,
            "top_items": [],
            "alerts": [],
            "balance_points": [],
        }

        conn = None

        try:
            conn = db_connect()
            cur = conn.cursor()

            try:
                cur.execute("SELECT COUNT(*) FROM items")
                result = cur.fetchone()
                stats["items_count"] = _safe_int(result[0] if result else 0)
            except Exception:
                pass

            try:
                cur.execute("SELECT COUNT(*) FROM suppliers")
                result = cur.fetchone()
                stats["suppliers_count"] = _safe_int(result[0] if result else 0)
            except Exception:
                pass

            try:
                cur.execute("SELECT COUNT(*) FROM customers")
                result = cur.fetchone()
                stats["customers_count"] = _safe_int(result[0] if result else 0)
            except Exception:
                pass

            try:
                cur.execute(
                    """
                    SELECT
                        name,
                        COALESCE(price, 0),
                        COALESCE(purchase_price, 0),
                        COALESCE(balance, 0)
                    FROM items
                    """
                )
                rows = cur.fetchall()
            except Exception:
                rows = []

            margins = []
            profit_rows = []

            for row in rows:
                name = row[0] if len(row) > 0 else "غير محدد"
                price = _safe_float(row[1] if len(row) > 1 else 0)
                cost = _safe_float(row[2] if len(row) > 2 else 0)
                balance = _safe_float(row[3] if len(row) > 3 else 0)

                if price > 0:
                    margins.append(((price - cost) / price) * 100)

                profit = (price - cost) * balance
                stock_value = cost * balance

                stats["total_balance"] += balance
                stats["stock_value"] += stock_value

                profit_rows.append({
                    "name": name or "غير محدد",
                    "profit": profit,
                    "balance": balance,
                    "price": price,
                    "cost": cost,
                })

                if balance <= 0:
                    stats["alerts"].append({
                        "name": name or "غير محدد",
                        "message": "الرصيد صفر ويحتاج إلى مراجعة",
                        "color": RED,
                        "bg": RED_LIGHT,
                        "icon": "!",
                    })
                elif balance <= 5:
                    stats["alerts"].append({
                        "name": name or "غير محدد",
                        "message": f"الرصيد منخفض: {_format_number(balance, 2)}",
                        "color": ORANGE,
                        "bg": ORANGE_LIGHT,
                        "icon": "!",
                    })

            if margins:
                stats["avg_margin"] = sum(margins) / len(margins)

            stats["total_profit"] = sum(
                item["profit"] for item in profit_rows
            )

            stats["top_items"] = sorted(
                profit_rows,
                key=lambda item: item["profit"],
                reverse=True,
            )[:5]

            stats["alerts"] = stats["alerts"][:5]

            balance_sorted = sorted(
                [
                    item["balance"]
                    for item in profit_rows
                    if item["balance"] >= 0
                ],
                reverse=True,
            )
            stats["balance_points"] = balance_sorted[:8]

        except Exception:
            pass

        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

        return stats

    # ------------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------------

    def _noop(self):
        pass

    def open_items(self):
        self.controller.show_frame(ItemsManagementPage)

    def open_statement(self):
        self.controller.show_frame(ItemsStatementPage)

    def open_add(self):
        self.controller.show_frame(AddPermissionPage)

    def open_withdraw(self):
        self.controller.show_frame(WithdrawPermissionPage)

    def open_inventory(self):
        self.controller.show_frame(InventoryPage)

    def open_movement(self):
        self.controller.show_frame(ItemMovementPage)

    def open_suppliers(self):
        self.controller.show_frame(SuppliersPage)

    def open_customers(self):
        self.controller.show_frame(CustomersPage)

    def open_supplier_account(self):
        self.controller.show_frame(SupplierAccountPage)

    def open_customer_account(self):
        self.controller.show_frame(CustomerAccountPage)

    def open_report(self):
        self.controller.show_frame(ReportPage)

    def open_expenses(self):
        self.controller.show_frame(ExpensesPage)

    def open_returns(self):
        self.controller.show_frame(ReturnsPage)

    # دوال التنقل للصفحات الجديدة
    def open_wastage(self):
        self.controller.show_frame(WastagePage)

    def open_adjustments(self):
        self.controller.show_frame(AdjustmentsPage)

    def open_transfers(self):
        self.controller.show_frame(TransfersPage)

    def open_license(self):
        """يفتح شاشة الترخيص/التفعيل مباشرة، بدون الحاجة لانتظار قفل النظام
        عند انتهاء الفترة التجريبية. يُستخدم هذا من زر الهيدر وأيضًا من داخل
        القائمة الجانبية وشارة حالة الترخيص، حتى يتمكن المستخدم من إدخال
        كود التفعيل في أي وقت يريده."""
        self.controller.show_license_status()

    # ------------------------------------------------------------------------
    # Refresh
    # ------------------------------------------------------------------------

    def refresh_dashboard(self):
        """إعادة بناء الداشبورد بعد تعديل البيانات."""
        self._stats = self._get_stats()

        self._unbind_mousewheel()
        self._unbind_side_mousewheel()

        for widget in self.winfo_children():
            widget.destroy()

        self._build_layout()
        self._build_sidebar()
        self._build_main_header()
        self._build_scroll_area()
        self._build_dashboard_content()
