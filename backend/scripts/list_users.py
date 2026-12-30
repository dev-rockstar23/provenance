"""List all registered users (no passwords)."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

async def main():
    from app.db import AsyncSessionLocal, engine, Base
    from app.models.user import User
    from sqlalchemy import select

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).order_by(User.created_at))
        users = result.scalars().all()

    print(f"\n{'='*60}")
    print(f"  PROVENANCE — Registered Users ({len(users)} total)")
    print(f"{'='*60}")
    for u in users:
        print(f"\n  Username:  {u.username}")
        print(f"  Email:     {u.email}")
        print(f"  Role:      {u.role.upper()}")
        print(f"  Mobile:    {u.mobile_number or '—'}")
        print(f"  Active:    {'Yes' if u.is_active else 'No'}")
        print(f"  ID:        {u.id}")
    print(f"\n{'='*60}\n")
    await engine.dispose()

asyncio.run(main())
