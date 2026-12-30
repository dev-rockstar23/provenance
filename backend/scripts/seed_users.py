"""
Seed the local SQLite database with one user of each role so the app
can be used immediately without a live Supabase connection.

Users created:
  Officer  → username: officer1   password: Officer@123
  Analyst  → username: analyst1   password: Analyst@123
  Admin    → username: admin1     password: Admin@123   mobile: 9999999999
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

USERS = [
    {
        "username": "officer1",
        "email":    "officer1@provenance.local",
        "mobile_number": None,
        "password": "Officer@123",
        "role":     "officer",
    },
    {
        "username": "analyst1",
        "email":    "analyst1@provenance.local",
        "mobile_number": None,
        "password": "Analyst@123",
        "role":     "analyst",
    },
    {
        "username": "admin1",
        "email":    "admin1@provenance.local",
        "mobile_number": "9999999999",
        "password": "Admin@123",
        "role":     "admin",
    },
]


async def main():
    from app.db import AsyncSessionLocal, engine, Base
    from app.models.user import User
    from app.security.passwords import hash_password
    from sqlalchemy import select

    # Ensure tables exist (safe on SQLite)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        for data in USERS:
            existing = (await db.execute(
                select(User).where(User.username == data["username"])
            )).scalar_one_or_none()

            if existing:
                print(f"  SKIP '{data['username']}' already exists")
                continue

            user = User(
                username=data["username"],
                email=data["email"],
                mobile_number=data["mobile_number"],
                password_hash=hash_password(data["password"]),
                role=data["role"],
                is_active=True,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            print(f"  OK Created {user.role:8s} -> username: {user.username:12s}  password: {data['password']}")

    await engine.dispose()
    print("\nDone. Open http://localhost:5173 and log in.")


if __name__ == "__main__":
    asyncio.run(main())
