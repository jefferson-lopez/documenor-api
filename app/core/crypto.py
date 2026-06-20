from __future__ import annotations

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import UserEncryptionKey

NONCE_SIZE = 12


def _encrypt(key: bytes, plaintext: bytes) -> bytes:
    nonce = os.urandom(NONCE_SIZE)
    return nonce + AESGCM(key).encrypt(nonce, plaintext, None)


def _decrypt(key: bytes, payload: bytes) -> bytes:
    nonce = payload[:NONCE_SIZE]
    ciphertext = payload[NONCE_SIZE:]
    return AESGCM(key).decrypt(nonce, ciphertext, None)


def generate_document_key() -> bytes:
    return AESGCM.generate_key(bit_length=256)


def encrypt_document_key(document_key: bytes) -> bytes:
    return _encrypt(get_settings().master_key_bytes(), document_key)


def decrypt_document_key(encrypted_document_key: bytes) -> bytes:
    return _decrypt(get_settings().master_key_bytes(), encrypted_document_key)


def get_user_document_key(db: Session, user_id: str) -> bytes:
    row = db.scalar(
        select(UserEncryptionKey)
        .where(UserEncryptionKey.user_id == user_id)
        .order_by(UserEncryptionKey.key_version.desc())
    )
    if row is None:
        raise RuntimeError("User does not have an encryption key")
    return decrypt_document_key(row.encrypted_document_key)


def encrypt_text(document_key: bytes, value: str | None) -> bytes | None:
    if value is None:
        return None
    return _encrypt(document_key, value.encode("utf-8"))


def decrypt_text(document_key: bytes, value: bytes | None) -> str | None:
    if value is None:
        return None
    return _decrypt(document_key, value).decode("utf-8")


def encrypt_bytes(document_key: bytes, value: bytes) -> bytes:
    return _encrypt(document_key, value)


def decrypt_bytes(document_key: bytes, value: bytes) -> bytes:
    return _decrypt(document_key, value)


def generate_master_key() -> str:
    return base64.urlsafe_b64encode(AESGCM.generate_key(bit_length=256)).decode("ascii")
