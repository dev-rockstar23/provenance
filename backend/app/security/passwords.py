"""
Argon2id password hashing — for PASSWORDS only.

For OTPs (short-lived 6-digit codes) we use HMAC-SHA256 which is 1000x faster
while still being secure for a code that expires in 5 minutes and allows only
3 attempts. Argon2id on a 6-digit OTP is wasteful and adds 70ms per login.

CRITICAL: argon2-cffi's verify(hash, plain) — hash is the FIRST argument.
Reversing the arguments raises InvalidHashError, not VerifyMismatchError.
"""
import hashlib
import hmac
import os
import secrets
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError

# One module-level instance — thread-safe, reuse it
_ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

# Separate HMAC key for OTP hashing — loaded from env at startup
# Falls back to a derived key if OTP_HMAC_KEY is not set (acceptable for OTPs)
_OTP_HMAC_KEY_ENV = "AUDIT_HMAC_KEY"  # reuse existing key rather than adding another var


def _get_otp_key() -> bytes:
    raw = os.environ.get(_OTP_HMAC_KEY_ENV, "provenance_otp_hmac_fallback_key_32bytes!!")
    return raw.encode()[:32].ljust(32, b"0")


# ── Password hashing (Argon2id) ───────────────────────────────────────────────

def hash_password(plain: str) -> str:
    """Hash a plaintext password with Argon2id. Returns the full hash string."""
    return _ph.hash(plain)


def verify_password(hashed: str, plain: str) -> bool:
    """
    Verify plaintext against stored Argon2id hash.
    Returns True on match, False on any failure.
    NEVER raises — all exceptions are caught.
    hash is FIRST argument, plain is SECOND.
    """
    try:
        _ph.verify(hashed, plain)   # hash FIRST, plain SECOND — do not reverse
        return True
    except VerifyMismatchError:
        return False
    except (VerificationError, InvalidHashError, Exception):
        return False


def needs_rehash(hashed: str) -> bool:
    """True when stored hash was created with weaker parameters."""
    return _ph.check_needs_rehash(hashed)


# ── OTP hashing (HMAC-SHA256) — fast, secure for short-lived codes ─────────────

def hash_otp(otp: str) -> str:
    """
    Hash a 6-digit OTP using HMAC-SHA256.
    ~1000x faster than Argon2id while still secure for a 5-minute, 3-attempt code.
    Returns hex digest.
    """
    return hmac.new(_get_otp_key(), otp.encode(), hashlib.sha256).hexdigest()


def verify_otp(stored_hash: str, submitted: str) -> bool:
    """
    Constant-time comparison of submitted OTP against stored HMAC hash.
    Returns True on match, False otherwise.
    """
    try:
        expected = hmac.new(_get_otp_key(), submitted.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(stored_hash, expected)
    except Exception:
        return False
