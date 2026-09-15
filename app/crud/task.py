from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate


async def get_tasks(
    db: AsyncSession,
    user_id: int,
    status: TaskStatus | None = None,
    category_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Task]:
    query = select(Task).where(Task.user_id == user_id)

    if status is not None:
        query = query.where(Task.status == status)
    if category_id is not None:
        query = query.where(Task.category_id == category_id)

    query = query.order_by(Task.created_at.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    return list(result.scalars().all())


async def get_task(db: AsyncSession, task_id: int, user_id: int) -> Task | None:
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def create_task(db: AsyncSession, task_in: TaskCreate, user_id: int) -> Task:
    task = Task(**task_in.model_dump(), user_id=user_id)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def update_task(db: AsyncSession, task: Task, task_in: TaskUpdate) -> Task:
    update_data = task_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)
    return task


async def delete_task(db: AsyncSession, task: Task) -> None:
    await db.delete(task)
    await db.commit()


async def get_task_stats(db: AsyncSession, user_id: int) -> dict[str, int]:
    result = await db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.user_id == user_id)
        .group_by(Task.status)
    )
    counts = {status.value: count for status, count in result.all()}
    counts["total"] = sum(counts.values())
    return counts
