# check_db.py
import asyncio

from sqlalchemy import text

from app.core.database import engine


async def main():
    async with engine.connect() as conn:
        version = await conn.execute(text("select version()"))
        print("OK:", version.scalar())
    await engine.dispose()


asyncio.run(main())
