import base64
import hashlib
import os

from cryptography.fernet import Fernet

from .config import settings


def _get_fernet() -> Fernet:
    raw_key = os.getenv("BANK_ENCRYPTION_KEY") or settings.bank_encryption_key
    if raw_key:
        try:
            return Fernet(raw_key.encode("utf-8"))
        except Exception:
            digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
            return Fernet(base64.urlsafe_b64encode(digest))

    secret = os.getenv("JWT_SECRET") or settings.jwt_secret
    if not secret:
        raise RuntimeError("BANK_ENCRYPTION_KEY or JWT_SECRET must be set")
    digest = hashlib.sha256(f"uniintern-bank:{secret}".encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_account_number(account_number: str) -> str:
    """Encrypt a bank account number with Fernet authenticated encryption."""
    return _get_fernet().encrypt(account_number.encode("utf-8")).decode("utf-8")


def decrypt_account_number(token: str) -> str:
    """Decrypt a stored bank account number token."""
    return _get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")


def mask_account_number(account_number: str | None) -> str | None:
    """Return a masked bank account string showing only the last 4 digits."""
    if not account_number:
        return None
    cleaned = account_number.strip()
    if len(cleaned) <= 4:
        return "*" * len(cleaned)
    return f"{'*' * (len(cleaned) - 4)}{cleaned[-4:]}"
