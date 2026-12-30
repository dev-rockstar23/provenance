"""
AES-256-GCM file encryption/decryption.

Storage format: [12-byte nonce][ciphertext+16-byte GCM tag]
The nonce is prepended to the ciphertext so both can be stored in a single file.

Key is loaded from AES_ENCRYPTION_KEY env var (base64-encoded 32 bytes).
Actual key material is NEVER logged, printed, or stored in the database.
"""
import base64
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from app.config import settings


def _get_key() -> bytes:
    """Load AES-256 key from environment. Returns 32 zero-bytes if placeholder (dev mode)."""
    raw = settings.AES_ENCRYPTION_KEY
    if raw in ("PLACEHOLDER", "PLACEHOLDER_RUN_generate_keys_py", ""):
        # Dev mode: use a fixed dev key (NOT for production)
        return b"\x00" * 32
    return base64.b64decode(raw)


def encrypt_file(input_path: str, output_path: str) -> str:
    """
    Encrypt a file at input_path, writing the encrypted output to output_path.
    Returns the hex-encoded nonce (for reference; nonce is also embedded in output).

    Format: output = nonce(12 bytes) + aesgcm_ciphertext_with_tag
    """
    key = _get_key()
    nonce = os.urandom(12)        # 96-bit random nonce — unique per encryption
    aesgcm = AESGCM(key)

    with open(input_path, "rb") as f:
        plaintext = f.read()

    ciphertext = aesgcm.encrypt(nonce, plaintext, None)  # None = no AAD

    with open(output_path, "wb") as f:
        f.write(nonce + ciphertext)   # nonce prepended

    return nonce.hex()


def decrypt_bytes(data: bytes) -> bytes:
    """
    Decrypt bytes in the AES-256-GCM storage format and return plaintext.
    Raises ValueError if decryption fails (tampered ciphertext or wrong key).
    """
    key = _get_key()
    aesgcm = AESGCM(key)

    if len(data) < 28:   # 12 nonce + 16 tag minimum
        raise ValueError("Encrypted file is too short to be valid")

    nonce = data[:12]
    ciphertext_with_tag = data[12:]

    try:
        return aesgcm.decrypt(nonce, ciphertext_with_tag, None)
    except Exception as exc:
        raise ValueError(f"Decryption failed: {exc}") from exc


def decrypt_file(encrypted_path: str) -> bytes:
    """Decrypt an AES-256-GCM encrypted file and return the plaintext bytes."""
    with open(encrypted_path, "rb") as f:
        return decrypt_bytes(f.read())
