"""
2Factor.in SMS OTP integration.

Uses AUTOGEN endpoint — 2Factor generates and sends the OTP via their
pre-approved DLT SMS template, which works without DLT registration on your end.

Since AUTOGEN manages the OTP value, we store a session ID and verify via
the 2Factor verify endpoint instead of local hash comparison.

For dev/fallback: OTP printed to terminal so login always works.
"""
import secrets
import httpx
from app.config import settings


class TwoFactorError(Exception):
    """Raised when SMS delivery fails."""


def generate_otp() -> str:
    """Cryptographically secure 6-digit OTP (used for local fallback only)."""
    return str(secrets.randbelow(900000) + 100000)


async def send_otp_autogen(phone: str) -> tuple[str, str]:
    """
    Send OTP via 2Factor.in AUTOGEN (uses their DLT-approved SMS template).
    Returns (session_id, otp_or_placeholder).
    
    AUTOGEN sends via TEXT MESSAGE — the /SMS/ route is text, not voice.
    If you receive a voice call, check your 2Factor.in account settings
    under OTP → Default Channel and set it to SMS.
    """
    api_key = settings.TWO_FACTOR_API_KEY

    if not api_key or api_key in ("YOUR_2FACTOR_IN_API_KEY_HERE", ""):
        # Dev fallback — no API key
        otp = generate_otp()
        print(f"\n[DEV OTP] No API key. OTP for {phone}: {otp}\n")
        return f"dev_{otp}", otp

    # AUTOGEN: 2Factor generates a code and sends it via SMS
    url = f"https://2factor.in/API/V1/{api_key}/SMS/{phone}/AUTOGEN/OTP1"

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url)

        try:
            data = resp.json()
        except Exception:
            raise TwoFactorError(f"Non-JSON from 2Factor.in: {resp.text[:200]}")

        if data.get("Status") == "Success":
            session_id = str(data.get("Details", ""))
            return session_id, f"AUTOGEN:{session_id}"

        detail = data.get("Details", "Unknown error")
        raise TwoFactorError(f"2Factor.in error: {detail}")

    except httpx.TimeoutException:
        raise TwoFactorError("2Factor.in timed out after 20s")
    except httpx.HTTPError as exc:
        raise TwoFactorError(f"Network error: {exc}")


async def verify_otp_autogen(session_id: str, otp: str) -> bool:
    """
    Verify an AUTOGEN OTP using 2Factor.in's verify endpoint.
    Returns True if valid, False otherwise.
    """
    api_key = settings.TWO_FACTOR_API_KEY

    if not api_key or api_key in ("YOUR_2FACTOR_IN_API_KEY_HERE", ""):
        # Dev fallback — session_id is "dev_{otp}"
        expected = session_id.replace("dev_", "")
        return otp == expected

    url = f"https://2factor.in/API/V1/{api_key}/SMS/VERIFY/{session_id}/{otp}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
        data = resp.json()
        return data.get("Status") == "Success" and "OTP Matched" in str(data.get("Details", ""))
    except Exception:
        return False


# Keep backward-compatible send_otp for auth.py
async def send_otp(phone: str, otp: str | None = None) -> str:
    """
    Wrapper used by auth.py.
    If otp is None, uses AUTOGEN. Returns session_id.
    """
    session_id, _ = await send_otp_autogen(phone)
    return session_id
