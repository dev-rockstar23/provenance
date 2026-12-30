"""
Tamper-evident audit service.

Every meaningful application action calls append_audit_log().
Each entry is:
  1. HMAC-SHA256 chained to the previous entry (detects insertions, deletions, modifications)
  2. Ed25519 signed (proves the system itself wrote the entry)

Ed25519 and HMAC keys are loaded from environment variables — never hardcoded.

GENESIS_HASH: the chain starts here. Any re-verification must start from this value.
"""
import base64
import hashlib
import hmac
import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.exceptions import InvalidSignature
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.audit import AuditLog

GENESIS_HASH = "0" * 64  # first entry uses this as previous_hash


# ── Key loading ───────────────────────────────────────────────────────────────

def _load_private_key() -> Ed25519PrivateKey | None:
    """Load Ed25519 private key from base64-encoded env var. Returns None if placeholder."""
    raw_b64 = settings.ED25519_PRIVATE_KEY
    if raw_b64 in ("PLACEHOLDER", "PLACEHOLDER_RUN_generate_keys_py", ""):
        return None
    try:
        raw = base64.b64decode(raw_b64)
        return Ed25519PrivateKey.from_private_bytes(raw)
    except Exception:
        return None


def _load_public_key() -> Ed25519PublicKey | None:
    raw_b64 = settings.ED25519_PUBLIC_KEY
    if raw_b64 in ("PLACEHOLDER", "PLACEHOLDER_RUN_generate_keys_py", ""):
        return None
    try:
        from cryptography.hazmat.primitives.serialization import load_der_public_key
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        raw = base64.b64decode(raw_b64)
        # Try raw 32-byte key first
        if len(raw) == 32:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            priv_b64 = settings.ED25519_PRIVATE_KEY
            if priv_b64 not in ("PLACEHOLDER", ""):
                priv = Ed25519PrivateKey.from_private_bytes(base64.b64decode(priv_b64))
                return priv.public_key()
        return None
    except Exception:
        return None


# ── HMAC chain ────────────────────────────────────────────────────────────────

def _compute_audit_hash(previous_hash: str, event_data: dict) -> str:
    """
    HMAC-SHA256(key=AUDIT_HMAC_KEY, msg=previous_hash + canonical_json(event_data))
    sort_keys=True + default=str ensures deterministic serialisation.
    """
    payload = previous_hash + json.dumps(event_data, sort_keys=True, default=str)
    return hmac.new(
        key=settings.AUDIT_HMAC_KEY.encode(),
        msg=payload.encode(),
        digestmod=hashlib.sha256,
    ).hexdigest()


def _sign_hash(current_hash: str) -> str:
    """Ed25519-sign current_hash. Returns base64 signature or 'UNSIGNED' if no key."""
    private_key = _load_private_key()
    if private_key is None:
        return "UNSIGNED"  # dev/placeholder mode
    signature = private_key.sign(current_hash.encode())
    return base64.b64encode(signature).decode()


def _build_event_data(
    event_type: str,
    actor_id: Optional[uuid.UUID],
    target_resource: str,
    target_id: Optional[uuid.UUID],
    metadata: Optional[dict],
    source_ip: str,
    result: str,
) -> dict:
    return {
        "event_type": event_type,
        "actor_id": str(actor_id) if actor_id else None,
        "target_resource": target_resource,
        "target_id": str(target_id) if target_id else None,
        "metadata": metadata or {},
        "source_ip": source_ip,
        "result": result,
    }


# ── Public API ────────────────────────────────────────────────────────────────

async def append_audit_log(
    db: AsyncSession,
    event_type: str,
    source_ip: str,
    result: str,  # "success" | "failure"
    actor_id: Optional[uuid.UUID] = None,
    target_resource: str = "system",
    target_id: Optional[uuid.UUID] = None,
    metadata: Optional[dict] = None,
) -> AuditLog:
    """
    Append a new HMAC-chained, Ed25519-signed audit log entry.
    Must be called AFTER the main operation succeeds (or fails) so the audit
    record accurately reflects the outcome.
    """
    # Get the most recent entry's hash to chain from
    result_row = await db.execute(
        select(AuditLog.current_hash).order_by(AuditLog.id.desc()).limit(1)
    )
    previous_hash: str = result_row.scalar_one_or_none() or GENESIS_HASH

    event_data = _build_event_data(
        event_type, actor_id, target_resource, target_id, metadata, source_ip, result
    )
    current_hash = _compute_audit_hash(previous_hash, event_data)
    signature = _sign_hash(current_hash)

    entry = AuditLog(
        actor_id=actor_id,
        event_type=event_type,
        target_resource=target_resource,
        target_id=target_id,
        metadata_json=metadata,
        source_ip=source_ip,
        result=result,
        previous_hash=previous_hash,
        current_hash=current_hash,
        ed25519_signature=signature,
    )
    db.add(entry)
    # Caller (get_db) commits the session
    return entry


async def verify_audit_chain(db: AsyncSession) -> dict:
    """
    Re-walk every audit log entry from genesis and verify the HMAC chain.
    Returns: {"valid": bool, "entries_verified": int, "broken_at": str|None}
    """
    rows = (
        await db.execute(select(AuditLog).order_by(AuditLog.id))
    ).scalars().all()

    if not rows:
        return {"valid": True, "entries_verified": 0, "broken_at": None}

    expected_prev = GENESIS_HASH
    for i, entry in enumerate(rows):
        if entry.previous_hash != expected_prev:
            return {
                "valid": False,
                "entries_verified": i,
                "broken_at": str(entry.event_id),
            }
        event_data = _build_event_data(
            entry.event_type,
            entry.actor_id,
            entry.target_resource,
            entry.target_id,
            entry.metadata_json,
            entry.source_ip,
            entry.result,
        )
        recomputed = _compute_audit_hash(entry.previous_hash, event_data)
        if recomputed != entry.current_hash:
            return {
                "valid": False,
                "entries_verified": i,
                "broken_at": str(entry.event_id),
            }
        expected_prev = entry.current_hash

    return {"valid": True, "entries_verified": len(rows), "broken_at": None}
