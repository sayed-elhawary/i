import hashlib

PHONE_NUMBER = "01553531373"

def generate_activation_code():
    data = f"{PHONE_NUMBER}_INVENTORY_SYSTEM_2026"
    hash_obj = hashlib.sha256(data.encode())
    code = hash_obj.hexdigest()[:16].upper()
    return f"{code[:4]}-{code[4:8]}-{code[8:12]}-{code[12:16]}"

print("رمز التفعيل الصحيح هو:", generate_activation_code())