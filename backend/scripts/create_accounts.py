"""
Create specific user accounts for Provenance.
Run from the backend directory:
    python scripts/create_accounts.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ACCOUNTS = [
    {
        "username":      "Sai",
        "email":         "saikarale2006@gmail.com",
        "mobile_number": "3682635372",
        "password":      "SAI_2026",
        "role":          "officer",
        "display":       "Officer (Sai)",
    },
    {
        "username":      "Amey",
        "email":         "btwitzron23@gmail.com",
        "mobile_number": "7219102308",
        "password":      "AMEY@2008",
        "role":          "analyst",
        "display":       "Analyst (Amey)",
    },
]


async def main():
    from app.db import AsyncSessionLocal, engine, Base
    from app.models.user import User
    from app.security.passwords import hash_password
    from sqlalchemy import select

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    print("\n=== Creating accounts ===\n")

    async with AsyncSessionLocal() as db:
        for acct in ACCOUNTS:
            existing = (await db.execute(
                select(User).where(User.username == acct["username"])
            )).scalar_one_or_none()

            if existing:
                print(f"  SKIP  {acct['display']} — username '{acct['username']}' already exists")
                continue

            user = User(
                username=acct["username"],
                email=acct["email"],
                mobile_number=acct["mobile_number"],
                password_hash=hash_password(acct["password"]),
                role=acct["role"],
                is_active=True,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            print(f"  OK    {acct['display']}")
            print(f"        username : {user.username}")
            print(f"        email    : {user.email}")
            if acct["mobile_number"]:
                print(f"        mobile   : {user.mobile_number}")
            print(f"        password : {acct['password']}")
            print(f"        role     : {user.role}")
            print()

    await engine.dispose()
    print("Done.")
    print()
    print("--- Login instructions ---")
    print("Officer (Sai)    -> http://localhost:5173/login")
    print("                    username: Sai  |  password: SAI_2026")
    print()
    print("Analyst (Amey)   -> http://localhost:5173/login")
    print("                    username: Amey  |  password: AMEY@2008")


if __name__ == "__main__":
    asyncio.run(main())
