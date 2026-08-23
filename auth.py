# auth.py
import os
import json
from datetime import datetime, timedelta
from encryption import encrypt_file_to_disk, decrypt_file_from_disk
from config import get_activation_file, get_password_file

# ============================================================
# دوال كلمة المرور (للحماية الإضافية - اختيارية)
# ============================================================

def get_password_from_file():
    password_file = get_password_file()
    try:
        decrypted = decrypt_file_from_disk(password_file)
        if decrypted:
            return decrypted.strip()
        else:
            with open(password_file, 'r', encoding='utf-8') as f:
                return f.read().strip()
    except Exception:
        default_password = "01553531373"
        encrypt_file_to_disk(password_file, default_password)
        return default_password

def save_password_to_file(password):
    return encrypt_file_to_disk(get_password_file(), password)

def check_password(entered_password):
    correct_password = get_password_from_file()
    return entered_password == correct_password

# ============================================================
# دوال التفعيل الرئيسية (شهري / مدى الحياة)
# ============================================================

def verify_activation_code(code):
    """
    التحقق من كود التفعيل وإرجاع نوع الترخيص إذا كان صحيحاً.
    - 'monthly' للترخيص الشهري (30 يوم)
    - 'lifetime' للترخيص مدى الحياة
    - None للكود غير الصحيح
    """
    if not code:
        return None
    clean_code = code.strip()
    # الأكواد مخفية هنا ولا تظهر في أي ملف آخر
    if clean_code == "01230784495@":
        return "monthly"
    elif clean_code == "01230784495@@":
        return "lifetime"
    else:
        return None

def save_activation(code, license_type):
    """
    حفظ بيانات التفعيل مشفرة في ملف.
    تحتوي البيانات على: الكود، النوع، تاريخ التفعيل، تاريخ الانتهاء (إن وجد).
    """
    try:
        data = {
            "code": code,
            "license_type": license_type,
            "activated_at": datetime.now().isoformat(),
            "expires_at": None,
            "machine": os.environ.get('COMPUTERNAME', 'unknown')
        }
        if license_type == "monthly":
            expiry = datetime.now() + timedelta(days=30)
            data["expires_at"] = expiry.isoformat()
        else:
            data["expires_at"] = "lifetime"
        return encrypt_file_to_disk(get_activation_file(), data)
    except Exception:
        return False

def load_activation():
    """تحميل بيانات التفعيل من الملف المشفر وإرجاعها كقاموس."""
    try:
        decrypted = decrypt_file_from_disk(get_activation_file())
        if decrypted:
            return json.loads(decrypted)
    except Exception:
        pass
    return None

def is_activated():
    """
    التحقق من صحة التفعيل:
    - إذا كان مدى الحياة => صحيح دائماً.
    - إذا كان شهرياً => التحقق من عدم انتهاء الصلاحية.
    - إذا لم يكن مفعلاً، نتحقق من صلاحية التجربة.
    """
    # 1. التحقق من التفعيل الدائم/الشهري
    data = load_activation()
    if data:
        license_type = data.get("license_type")
        if license_type == "lifetime":
            return True
        elif license_type == "monthly":
            expires_at = data.get("expires_at")
            if expires_at:
                try:
                    expiry = datetime.fromisoformat(expires_at)
                    return datetime.now() <= expiry
                except:
                    pass

    # 2. إذا لم يكن مفعلاً، نتحقق من التجربة (عبر trial.py)
    try:
        from trial import is_trial_valid
        return is_trial_valid()
    except:
        return False

def get_license_type():
    """إرجاع نوع الترخيص (monthly, lifetime, None)."""
    data = load_activation()
    return data.get("license_type") if data else None

def get_license_expiry():
    """إرجاع تاريخ انتهاء الترخيص كـ datetime أو None (إذا كان مدى الحياة)."""
    data = load_activation()
    if data:
        expiry = data.get("expires_at")
        if expiry and expiry != "lifetime":
            try:
                return datetime.fromisoformat(expiry)
            except:
                pass
    return None

def check_license_status():
    """
    إرجاع قاموس مفصل بحالة الترخيص:
    - activated: bool
    - message: str
    - type: str | None
    - days_left: int | None (للشهري فقط)
    """
    data = load_activation()
    if not data:
        # التحقق من التجربة
        try:
            from trial import check_trial_status
            trial_status = check_trial_status()
            if trial_status.get("valid", False):
                return {
                    "activated": True,
                    "message": trial_status.get("message", "نسخة تجريبية"),
                    "type": "trial",
                    "days_left": trial_status.get("days_left", 0)
                }
            else:
                return {
                    "activated": False,
                    "message": trial_status.get("message", "البرنامج غير مفعل"),
                    "type": None
                }
        except:
            return {"activated": False, "message": "البرنامج غير مفعل", "type": None}

    license_type = data.get("license_type")
    if license_type == "lifetime":
        return {"activated": True, "message": "مفعل مدى الحياة", "type": "lifetime"}
    elif license_type == "monthly":
        expiry = get_license_expiry()
        if expiry:
            if datetime.now() <= expiry:
                days_left = (expiry - datetime.now()).days
                return {"activated": True, "message": f"متبقي {days_left} يوم", "type": "monthly", "days_left": days_left}
            else:
                return {"activated": False, "message": "انتهت صلاحية الترخيص الشهري", "type": "monthly"}
        else:
            return {"activated": False, "message": "بيانات الترخيص غير مكتملة", "type": "monthly"}
    else:
        return {"activated": False, "message": "نوع ترخيص غير معروف", "type": None}

def check_trial_limits_before_action():
    """
    دالة للتحقق من حدود التجربة قبل أي عملية (للتوافق مع الكود القديم).
    """
    from trial import check_trial_limits, is_trial_valid, check_trial_status
    if is_activated():
        return True, "مفعل بالكامل"
    if not is_trial_valid():
        status = check_trial_status()
        return False, status.get("message", "النسخة التجريبية غير صالحة")
    result = check_trial_limits()
    return result["allowed"], result["message"]