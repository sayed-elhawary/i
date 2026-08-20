# encryption.py
import base64
import json
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


def get_encryption_key():
    password = b"INVENTORY_SECURE_KEY_2026"
    salt = b"fixed_salt_2026"
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password))
    return key


def encrypt_file(content):
    try:
        key = get_encryption_key()
        f = Fernet(key)
        if isinstance(content, str):
            content = content.encode('utf-8')
        elif isinstance(content, dict):
            content = json.dumps(content, ensure_ascii=False).encode('utf-8')
        encrypted = f.encrypt(content)
        return encrypted
    except Exception:
        if isinstance(content, str):
            return content.encode('utf-8')
        return json.dumps(content, ensure_ascii=False).encode('utf-8')


def decrypt_file(encrypted_content):
    try:
        key = get_encryption_key()
        f = Fernet(key)
        decrypted = f.decrypt(encrypted_content)
        return decrypted.decode('utf-8')
    except Exception:
        return None


def encrypt_file_to_disk(file_path, data):
    try:
        encrypted = encrypt_file(data)
        with open(file_path, 'wb') as f:
            f.write(encrypted)
        return True
    except Exception:
        return False


def decrypt_file_from_disk(file_path):
    try:
        if os.path.exists(file_path):
            with open(file_path, 'rb') as f:
                encrypted_data = f.read()
                return decrypt_file(encrypted_data)
    except Exception:
        pass
    return None