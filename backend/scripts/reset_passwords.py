"""
Reset passwords for Officer and Analyst accounts.
Run this once, then use the new passwords to log in.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

NEW_OFFICER_PASSWORD  = "Officer@2026"
NEW_ANALYST_PASSWORD  = "Analyst@2026"

async def main():
    from app.db import AsyncSessionLocal, engine, Base
    from app.models.user import User
    from app.security.passwords import hash_password
    from sqlalchemy import select

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Reset Officer
        r1 = await db.execute(select(User).where(User.username == "John Wick"))
        officer = r1.scalar_one_or_none()
        if officer:
            officer.password_hash = hash_password(NEW_OFFICER_PASSWORD)
            officer.failed_login_attempts = 0
            officer.locked_until = None
            print(f"✓ Reset password for Officer: {officer.username}")
            print(f"  New password: {NEW_OFFICER_PASSWORD}")
        else:
            print("✗ Officer 'John Wick' not found")

        # Reset Analyst
        r2 = await db.execute(select(User).where(User.username == "Jonny English"))
        analyst = r2.scalar_one_or_none()
        if analyst:
            analyst.password_hash = hash_password(NEW_ANALYST_PASSWORD)
            analyst.failed_login_attempts = 0
            analyst.locked_until = None
            print(f"✓ Reset password for Analyst: {analyst.username}")
            print(f"  New password: {NEW_ANALYST_PASSWORD}")
        else:
            print("✗ Analyst 'Jonny English' not found")

        await db.commit()
        print("\nDone. Passwords updated in Supabase.")
        print("\nLogin credentials:")
        print(f"  Officer  → username: John Wick     | password: {NEW_OFFICER_PASSWORD}")
        print(f"  Analyst  → username: Jonny English | password: {NEW_ANALYST_PASSWORD}")

    await engine.dispose()

asyncio.run(main())
