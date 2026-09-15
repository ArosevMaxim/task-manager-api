import asyncio
import sys

# Переключение на SelectorEventLoop для Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import text
from app.core.database import engine

async def test():
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        print("Результат:", result.scalar())

asyncio.run(test())