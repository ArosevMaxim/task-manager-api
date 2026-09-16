import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.celery_app import celery_app
from app.core.config import settings
from app.crud.recurring import spawn_due_tasks
from app.models.task import Task, TaskStatus

logger = logging.getLogger("app.tasks")


def run_async(coro):
    """Мост между синхронным Celery и асинхронным кодом приложения."""
    return asyncio.run(coro)


async def _with_session(handler):
    """Отдельный движок на вызов: у Celery нет постоянного цикла событий."""
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_maker = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    try:
        async with session_maker() as session:
            return await handler(session)
    finally:
        await engine.dispose()


@celery_app.task(name="app.tasks.scheduler.spawn_recurring")
def spawn_recurring() -> int:
    """Создать задачи по правилам, чей момент наступил."""
    created = run_async(_with_session(spawn_due_tasks))
    if created:
        logger.info("Создано задач по расписанию: %s", created)
    return created


@celery_app.task(name="app.tasks.scheduler.auto_start")
def auto_start() -> int:
    """Перевести в работу задачи, у которых наступило время начала."""

    async def handler(session: AsyncSession) -> int:
        now = datetime.now(UTC)

        result = await session.execute(
            select(Task.id).where(
                Task.status == TaskStatus.todo,
                Task.start_at.is_not(None),
                Task.start_at <= now,
            )
        )
        ids = list(result.scalars().all())
        if not ids:
            return 0

        await session.execute(
            update(Task)
            .where(Task.id.in_(ids))
            .values(status=TaskStatus.in_progress, started_at=now)
        )
        await session.commit()
        return len(ids)

    started = run_async(_with_session(handler))
    if started:
        logger.info("Задач переведено в работу: %s", started)
    return started
