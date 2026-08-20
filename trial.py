# trial.py
import os
import json
import hashlib
import uuid
import base64
from datetime import datetime
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from config import get_data_folder, get_db_path

# ========== الإعدادات ==========
TRIAL_DAYS = 10
MAX_ITEMS_TRIAL = 50
MAX_TRANSACTIONS_TRIAL = 100

def get_trial_file():
    return os.path.join(get_data_folder(), "trial_data.enc")

def get_last_run_file():
    return os.path.join(get_data_folder(), "last_run.dat")

def get_activated_file():
    return os.path.join(get_data_folder(), "activated.lic")

# ========== دوال التشفير ==========
def get_machine_id():
    try:
        import socket, getpass, platform
        hostname = socket.gethostname()
        username = getpass.getuser()
        system = platform.system()
        processor = platform.processor()
        info = f"{hostname}-{username}-{system}-{processor}"
        return hashlib.md5(info.encode()).hexdigest()[:16]
    except:
        return str(uuid.uuid4())[:16]

def get_encryption_key():
    machine_id = get_machine_id()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b'my_salt_123456',
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(machine_id.encode()))
    return key

def encrypt_data(data):
    key = get_encryption_key()
    f = Fernet(key)
    json_str = json.dumps(data, ensure_ascii=False)
    encrypted = f.encrypt(json_str.encode('utf-8'))
    return base64.b64encode(encrypted).decode('utf-8')

def decrypt_data(encrypted_str):
    try:
        key = get_encryption_key()
        f = Fernet(key)
        decrypted = f.decrypt(base64.b64decode(encrypted_str))
        return json.loads(decrypted.decode('utf-8'))
    except:
        return None

# ========== دوال التعامل مع بيانات التجربة ==========
def get_trial_data():
    trial_file = get_trial_file()
    if not os.path.exists(trial_file):
        return None
    try:
        with open(trial_file, 'r', encoding='utf-8') as f:
            encrypted = f.read().strip()
            return decrypt_data(encrypted)
    except:
        return None

def save_trial_data(data):
    try:
        encrypted = encrypt_data(data)
        with open(get_trial_file(), 'w', encoding='utf-8') as f:
            f.write(encrypted)
        return True
    except:
        return False

def get_last_run_date():
    last_run_file = get_last_run_file()
    if not os.path.exists(last_run_file):
        return None
    try:
        with open(last_run_file, 'r') as f:
            date_str = f.read().strip()
            return datetime.fromisoformat(date_str)
    except:
        return None

def update_last_run_date():
    try:
        with open(get_last_run_file(), 'w') as f:
            f.write(datetime.now().isoformat())
        return True
    except:
        return False

# ========== الوظائف الأساسية ==========
def is_activated():
    activated_file = get_activated_file()
    if os.path.exists(activated_file):
        try:
            with open(activated_file, 'r') as f:
                saved_id = f.read().strip()
                return saved_id == get_machine_id()
        except:
            pass
    return False

def start_trial():
    if get_trial_data() is not None:
        return False
    trial_data = {
        "machine_id": get_machine_id(),
        "start_date": datetime.now().isoformat(),
        "is_trial": True
    }
    if save_trial_data(trial_data):
        update_last_run_date()
        return True
    return False

def check_trial_status():
    if is_activated():
        return {
            "valid": True,
            "message": "البرنامج مفعل بشكل دائم",
            "days_left": float('inf'),
            "is_activated": True,
            "tampered": False
        }

    trial_data = get_trial_data()
    if not trial_data:
        return {
            "valid": False,
            "message": "لم يتم بدء النسخة التجريبية",
            "days_left": 0,
            "is_activated": False,
            "tampered": False
        }

    if trial_data.get("machine_id") != get_machine_id():
        return {
            "valid": False,
            "message": "بيانات التجربة غير صالحة لهذا الجهاز",
            "days_left": 0,
            "is_activated": False,
            "tampered": True
        }

    last_run = get_last_run_date()
    current_date = datetime.now()

    if last_run is not None:
        if current_date < last_run:
            return {
                "valid": False,
                "message": "تم اكتشاف تغيير في تاريخ النظام، يرجى تفعيل البرنامج",
                "days_left": 0,
                "is_activated": False,
                "tampered": True
            }

    update_last_run_date()

    start_date = datetime.fromisoformat(trial_data["start_date"])
    days_used = (current_date - start_date).days

    if days_used >= TRIAL_DAYS:
        return {
            "valid": False,
            "message": f"انتهت النسخة التجريبية (كانت {TRIAL_DAYS} يوماً)",
            "days_left": 0,
            "is_activated": False,
            "tampered": False
        }

    days_left = TRIAL_DAYS - days_used
    return {
        "valid": True,
        "message": f"متبقي {days_left} يوم",
        "days_left": days_left,
        "start_date": trial_data["start_date"],
        "is_activated": False,
        "tampered": False
    }

def check_trial_limits():
    try:
        import sqlite3
        conn = sqlite3.connect(get_db_path())
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM items")
        item_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM transactions")
        trans_count = cur.fetchone()[0]

        conn.close()

        if item_count >= MAX_ITEMS_TRIAL:
            return {
                "allowed": False,
                "message": f"تجاوزت الحد الأقصى للأصناف ({MAX_ITEMS_TRIAL})"
            }

        if trans_count >= MAX_TRANSACTIONS_TRIAL:
            return {
                "allowed": False,
                "message": f"تجاوزت الحد الأقصى للمعاملات ({MAX_TRANSACTIONS_TRIAL})"
            }

        return {"allowed": True, "message": "يمكنك الاستمرار"}

    except Exception as e:
        return {"allowed": True, "message": "يمكنك الاستمرار"}

def activate_software(activation_code):
    expected = f"ACTIVATE-{get_machine_id()[:8]}"
    if activation_code == expected:
        try:
            with open(get_activated_file(), 'w') as f:
                f.write(get_machine_id())
            # حذف ملفات التجربة
            for f in [get_trial_file(), get_last_run_file()]:
                if os.path.exists(f):
                    os.remove(f)
            return True
        except:
            return False
    return False

def is_trial_valid():
    status = check_trial_status()
    return status.get("valid", False) and not status.get("tampered", False)

def get_trial_days_left():
    status = check_trial_status()
    return status.get("days_left", 0)