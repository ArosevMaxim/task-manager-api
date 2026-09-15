from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from pydantic_settings import BaseSettings
from typing import AsyncGenerator

class Settings(BaseSettings):
    DATABASE_URL: str

    class Config:
        env_file = ".env"

settings = Settings()

# Создаём асинхронный движок (подключение к БД)
engine = create_async_engine(settings.DATABASE_URL, echo=True)

# Фабрика сессий (каждая сессия — это одно соединение с БД)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

# Базовый класс для всех моделей (таблиц)
Base = declarative_base()

# Функция-зависимость, которую будем использовать в эндпоинтах
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session