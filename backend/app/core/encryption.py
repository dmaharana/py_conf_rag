from cryptography.fernet import Fernet
from app.config.settings import settings
import base64

def get_encryption_key() -> bytes:
    """Convert 32-byte key to Fernet-compatible key"""
    key_bytes = settings.ENCRYPTION_KEY.encode()
    return base64.urlsafe_b64encode(key_bytes[:32])

cipher = Fernet(get_encryption_key())

def encrypt_token(token: str) -> str:
    """Encrypt sensitive token data"""
    if not token:
        return None
    encrypted = cipher.encrypt(token.encode())
    return encrypted.decode()

def decrypt_token(encrypted_token: str) -> str:
    """Decrypt sensitive token data"""
    if not encrypted_token:
        return None
    try:
        decrypted = cipher.decrypt(encrypted_token.encode())
        return decrypted.decode()
    except Exception:
        return None
