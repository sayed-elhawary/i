# auth.py
import os
import json
from datetime import datetime
from encryption import encrypt_file_to_disk, decrypt_file_from_disk
from config import get_activation_file, get_password_file, ACTIVATION_CODE

from trial import (
    is_activated as trial_is_activated,
    check_trial_limits,
    is_trial_valid,
    check_trial_status,
    get_activated_file
)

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

def generate_activation_code():
    return ACTIVATION_CODE

def verify_activation_code(code):
    if not code:
        return False
    clean_code = code.replace("-", "").replace(" ", "").upper()
    expected_code = generate_activation_code()
    expected_clean = expected_code.replace("-", "").upper()
    return clean_code == expected_clean

def save_activation(code):
    try:
        data = {
            "code": code,
            "activated_at": datetime.now().isoformat(),
            "machine": os.environ.get('COMPUTERNAME', 'unknown')
        }
        return encrypt_file_to_disk(get_activation_file(), data)
    except Exception:
        return False

def load_activation():
    try:
        decrypted = decrypt_file_from_disk(get_activation_file())
        if decrypted:
            data = json.loads(decrypted)
            return data.get('code')
    except Exception:
        pass
    return None

def is_activated():
    if os.path.exists(get_activation_file()):
        code = load_activation()
        if code and verify_activation_code(code):
            return True
    if trial_is_activated():
        return True
    return is_trial_valid()

def check_trial_limits_before_action():
    if os.path.exists(get_activation_file()):
        code = load_activation()
        if code and verify_activation_code(code):
            return True, "مفعل بالكامل"
    if trial_is_activated():
        return True, "مفعل بالكامل"

    if not is_trial_valid():
        status = check_trial_status()
        return False, status.get("message", "النسخة التجريبية غير صالحة")

    result = check_trial_limits()
    return result["allowed"], result["message"]