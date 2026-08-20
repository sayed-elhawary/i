# config.py
import os
import sys
import json
import tkinter as tk
from tkinter import filedialog

APP_VERSION = "3.0.0 Lite"
ACTIVATION_CODE = "00DE-C4CE-4935-A06B"
AUTOCOMPLETE_DELAY_MS = 80
SEARCH_RESULT_LIMIT = 100
FONT = "Arial"

# الألوان
COLORS = {
    "bg": "#F3F4F6",
    "card": "#FFFFFF",
    "border": "#E5E7EB",
    "border_soft": "#D1D5DB",
    "primary": "#2563EB",
    "primary_dark": "#1D4ED8",
    "primary_soft": "#EFF6FF",
    "success": "#16A34A",
    "success_dark": "#15803D",
    "success_soft": "#F0FDF4",
    "danger": "#DC2626",
    "danger_dark": "#B91C1C",
    "danger_soft": "#FEF2F2",
    "warning": "#EA580C",
    "warning_dark": "#C2410C",
    "warning_soft": "#FFF7ED",
    "purple": "#9333EA",
    "purple_dark": "#7E22CE",
    "teal": "#0D9488",
    "teal_dark": "#0F766E",
    "cyan": "#0891B2",
    "cyan_dark": "#0E7490",
    "gold": "#CA8A04",
    "gold_dark": "#A16207",
    "gray": "#6B7280",
    "gray_dark": "#4B5563",
    "info": "#3B82F6",
    "text": "#111827",
    "text_soft": "#374151",
    "text_muted": "#6B7280",
    "row_alt": "#F9FAFB",
}

def darken(color_key):
    dark_map = {
        COLORS["primary"]: COLORS["primary_dark"],
        COLORS["success"]: COLORS["success_dark"],
        COLORS["danger"]: COLORS["danger_dark"],
        COLORS["warning"]: COLORS["warning_dark"],
        COLORS["purple"]: COLORS["purple_dark"],
        COLORS["teal"]: COLORS["teal_dark"],
        COLORS["cyan"]: COLORS["cyan_dark"],
        COLORS["gold"]: COLORS["gold_dark"],
        COLORS["gray"]: COLORS["gray_dark"],
        COLORS["info"]: COLORS["primary_dark"],
    }
    return dark_map.get(color_key, color_key)

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ==================== إدارة مجلد البيانات ====================

SETTINGS_FILE_NAME = "data_folder_settings.json"
_DATA_FOLDER = None  # سيتم تعيينه لاحقاً

def get_settings_folder():
    if getattr(sys, 'frozen', False):
        appdata = os.getenv('APPDATA')
        if appdata:
            folder = os.path.join(appdata, 'Halls', 'InventorySystem')
        else:
            folder = os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming', 'Halls', 'InventorySystem')
    else:
        folder = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(folder, exist_ok=True)
    return folder

SETTINGS_FOLDER = get_settings_folder()
SETTINGS_FILE = os.path.join(SETTINGS_FOLDER, SETTINGS_FILE_NAME)

def load_data_folder_from_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                folder = data.get('data_folder')
                if folder and os.path.exists(folder):
                    return folder
        except:
            pass
    return None

def save_data_folder_to_settings(folder):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump({'data_folder': folder}, f, ensure_ascii=False, indent=2)
        return True
    except:
        return False

def ask_user_for_data_folder(parent=None):
    root = tk.Tk() if parent is None else parent
    root.withdraw()
    root.attributes('-topmost', True)
    folder = filedialog.askdirectory(
        parent=root,
        title="اختر مجلد حفظ البيانات (قاعدة البيانات، الملفات، ...)",
        mustexist=False
    )
    root.attributes('-topmost', False)
    if parent is None:
        root.destroy()
    if folder:
        os.makedirs(folder, exist_ok=True)
        return folder
    return None

def initialize_data_folder(parent=None):
    folder = load_data_folder_from_settings()
    if folder:
        set_data_folder(folder)
        return folder

    folder = ask_user_for_data_folder(parent)
    if folder:
        set_data_folder(folder)
        save_data_folder_to_settings(folder)
        return folder

    # حل أخير: مجلد افتراضي
    if getattr(sys, 'frozen', False):
        default = os.path.join(os.getenv('APPDATA'), 'Halls', 'InventorySystem_Default')
    else:
        default = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(default, exist_ok=True)
    set_data_folder(default)
    save_data_folder_to_settings(default)
    return default

def set_data_folder(folder):
    global _DATA_FOLDER
    _DATA_FOLDER = folder
    os.makedirs(_DATA_FOLDER, exist_ok=True)

def get_data_folder():
    if _DATA_FOLDER is None:
        raise RuntimeError("لم يتم تعيين مجلد البيانات بعد. استدعِ initialize_data_folder أولاً.")
    return _DATA_FOLDER

def get_db_path():
    return os.path.join(get_data_folder(), "inventory.db")

def get_password_file():
    return os.path.join(get_data_folder(), "password.txt")

def get_activation_file():
    return os.path.join(get_data_folder(), "activation.lic")

# هذه المتغيرات للتوافق مع الكود القديم (تُقرأ عبر الدوال)
@property
def DB_PATH():
    return get_db_path()

@property
def PASSWORD_FILE():
    return get_password_file()

@property
def ACTIVATION_FILE():
    return get_activation_file()