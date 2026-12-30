import asyncio, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

async def run():
    from app.db import AsyncSessionLocal, engine
    from app.models.user import User
    from sqlalchemy import select
    import logging
    logging.disable(logging.CRITICAL)  # suppress SQLAlchemy logs

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).order_by(User.created_at))
        users = result.scalars().all()

    out_path = os.path.join(os.path.dirname(__file__), "users_list.txt")
    with open(out_path, "w") as f:
        f.write(f"PROVENANCE — All Registered Users ({len(users)} total)\n")
        f.write("=" * 60 + "\n\n")
        for u in users:
            f.write(f"Username    : {u.username}\n")
            f.write(f"Role        : {u.role.upper()}\n")
            f.write(f"Email       : {u.email}\n")
            f.write(f"Mobile      : {u.mobile_number or '(none)'}\n")
            f.write(f"Active      : {'YES' if u.is_active else 'NO — deactivated'}\n")
            f.write(f"User ID     : {u.id}\n")
            f.write("-" * 40 + "\n")

    await engine.dispose()
    print(f"Written to {out_path}")

asyncio.run(run())
