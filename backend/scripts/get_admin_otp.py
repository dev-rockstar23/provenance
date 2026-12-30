"""
Generate a fresh OTP for the admin account and print it to the console.
Run this whenever you need to log in as admin:
    python scripts/get_admin_otp.py
Then enter the printed OTP at http://localhost:5173/admin
"""
import asyncio, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ADMIN_MOBILE = "9421915340"   # Pradnya admin account

async def main():
    from app.db import AsyncSessionLocal
    from app.models.audit import OTPVerification
    from app.models.user import User
    from app.security.passwords import hash_otp
    from app.integrations.twofactor import generate_otp
    from sqlalchemy import select
    from datetime import datetime, timedelta, timezone

    async with AsyncSessionLocal() as db:
        user_result = await db.execute(
            select(User).where(
                User.mobile_number == ADMIN_MOBILE,
                User.role == "admin",
            )
        )
        user = user_result.scalar_one_or_none()
        if not user:
            print("Admin account not found for mobile " + ADMIN_MOBILE)
            return

        otp = generate_otp()
        otp_hash = hash_otp(otp)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

        record = OTPVerification(
            user_id=user.id,
            otp_hash=otp_hash,
            expires_at=expires_at,
            attempt_count=0,
            purpose="admin_login",
        )
        db.add(record)
        await db.commit()

        print("")
        print("=" * 50)
        print("  Admin OTP for: " + user.username + " (" + user.email + ")")
        print("  Mobile number: " + ADMIN_MOBILE)
        print("")
        print("  YOUR OTP IS:  " + otp)
        print("")
        print("  Valid for 10 minutes.")
        print("  Go to: http://localhost:5173/admin")
        print("  Enter mobile: " + ADMIN_MOBILE)
        print("  Then enter OTP: " + otp)
        print("=" * 50)
        print("")

    from app.db import engine
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
