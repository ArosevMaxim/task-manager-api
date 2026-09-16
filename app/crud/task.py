from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate


def _now() -> datetime:
    return datetime.now(UTC)


async def get_tasks(
    db: AsyncSession,
    user_id: int,
    status: TaskStatus | None = None,
    category_id: int | None = None,
    overdue_only: bool = False,
    range_start: datetime | None = None,
    range_end: datetime | None = None,
    limit: int = 200,
    offset: int = 0,
) -> list[Task]:
    query = select(Task).where(Task.user_id == user_id)

    if status is not None:
        query = query.where(Task.status == status)
    if category_id is not None:
        query = query.where(Task.category_id == category_id)
    if overdue_only:
        query = query.where(
            Task.due_at.is_not(None),
            Task.due_at < _now(),
            Task.status != TaskStatus.done,
        )
    if range_start is not None and range_end is not None:
        query = query.where(
            or_(
                Task.start_at.between(range_start, range_end),
                Task.due_at.between(range_start, range_end),
            )
        )

    query = query.order_by(Task.start_at.asc().nulls_last(), Task.created_at.desc())
    query = query.limit(limit).offset(offset)

    result = await db.execute(query)
    return list(result.scalars().all())


async def get_task(db: AsyncSession, task_id: int, user_id: int) -> Task | None:
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    return result.scalar_one_or_none()


def _apply_status_change(task: Task, new_status: TaskStatus) -> None:
    """Побочные эффекты перехода между статусами."""
    if new_status is task.status:
        return

    now = _now()

    if new_status is TaskStatus.in_progress:
        if task.started_at is None:
            task.started_at = now
        # относительный срок превращается в конкретный в момент взятия в работу
        if task.due_at is None and task.duration_minutes is not None:
            task.due_at = now + timedelta(minutes=task.duration_minutes)
        task.completed_at = None

    elif new_status is TaskStatus.done:
        task.completed_at = now

    elif new_status is TaskStatus.todo:
        task.started_at = None
        task.completed_at = None

    task.status = new_status


async def create_task(db: AsyncSession, task_in: TaskCreate, user_id: int) -> Task:
    data = task_in.model_dump()
    status = data.pop("status")

    task = Task(**data, user_id=user_id)
    _apply_status_change(task, status)

    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def update_task(db: AsyncSession, task: Task, task_in: TaskUpdate) -> Task:
    changes = task_in.model_dump(exclude_unset=True)
    new_status = changes.pop("status", None)

    for field, value in changes.items():
        setattr(task, field, value)

    if new_status is not None:
        _apply_status_change(task, new_status)

    await db.commit()
    await db.refresh(task)
    return task


async def delete_task(db: AsyncSession, task: Task) -> None:
    await db.delete(task)
    await db.commit()


async def get_task_stats(db: AsyncSession, user_id: int) -> dict[str, int]:
    by_status = await db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.user_id == user_id)
        .group_by(Task.status)
    )
    counts = {status.value: count for status, count in by_status.all()}

    overdue = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.due_at.is_not(None),
            Task.due_at < _now(),
            Task.status != TaskStatus.done,
        )
    )

    counts["total"] = sum(counts.values())
    counts["overdue"] = overdue.scalar() or 0
    return counts
