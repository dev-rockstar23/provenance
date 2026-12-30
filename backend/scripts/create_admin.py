"""
Create the first Admin account interactively.
Run this once after `alembic upgrade head`.

Usage:
    python scripts/create_admin.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


async def main():
    from app.db import AsyncSessionLocal, engine, Base
    from app.models.user import User
    from app.security.passwords import hash_password
    from sqlalchemy import select

    print("\n" + "=" * 50)
    print("  PROVENANCE — Create Admin Account")
    print("=" * 50 + "\n")

    username = input("Admin username: ").strip()
    email    = input("Admin email: ").strip()
    mobile   = input("Admin mobile number (10 digits, for OTP): ").strip()
    password = input("Admin password (min 8 chars): ").strip()

    if not all([username, email, mobile, password]):
        print("All fields are required.")
        return

    if len(password) < 8:
        print("Password must be at least 8 characters.")
        return

    # Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Check for existing admin
        existing = await db.execute(select(User).where(User.username == username))
        if existing.scalar_one_or_none():
            print(f"\n✗ Username '{username}' already exists.")
            return

        admin = User(
            username=username,
            email=email,
            mobile_number=mobile,
            role="admin",
            password_hash=hash_password(password),
            is_active=True,
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        print(f"\n✓ Admin account created: {admin.username} (ID: {admin.id})")
        print(f"  Mobile: {admin.mobile_number}")
        print("\nYou can now log in at the Admin login page using your mobile number.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
