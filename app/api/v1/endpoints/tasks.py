from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.core.cache import drop_cached, get_cached, set_cached, stats_key
from app.crud.category import get_category
from app.crud.task import (
    create_task,
    delete_task,
    get_task,
    get_task_stats,
    get_tasks,
    update_task,
)
from app.models.task import TaskStatus
from app.models.user import User
from app.schemas.task import TaskCreate, TaskRead, TaskStats, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskRead])
async def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    category_id: int | None = Query(default=None),
    overdue: bool = Query(default=False),
    range_start: datetime | None = Query(default=None, alias="from"),
    range_end: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_tasks(
        db,
        user_id=current_user.id,
        status=status_filter,
        category_id=category_id,
        overdue_only=overdue,
        range_start=range_start,
        range_end=range_end,
        limit=limit,
        offset=offset,
    )


@router.get("/stats", response_model=TaskStats)
async def task_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    key = stats_key(current_user.id)

    cached = await get_cached(key)
    if cached is not None:
        return TaskStats(**cached)

    stats = await get_task_stats(db, current_user.id)
    await set_cached(key, stats)
    return TaskStats(**stats)


@router.get("/{task_id}", response_model=TaskRead)
async def read_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await get_task(db, task_id, current_user.id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return task


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def add_task(
    task_in: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if task_in.category_id is not None:
        category = await get_category(db, task_in.category_id, current_user.id)
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
            )
    task = await create_task(db, task_in, current_user.id)
    await drop_cached(stats_key(current_user.id))
    return task


@router.patch("/{task_id}", response_model=TaskRead)
async def edit_task(
    task_id: int,
    task_in: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await get_task(db, task_id, current_user.id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )

    if task_in.category_id is not None:
        category = await get_category(db, task_in.category_id, current_user.id)
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
            )

    task = await update_task(db, task, task_in)
    await drop_cached(stats_key(current_user.id))
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await get_task(db, task_id, current_user.id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    await delete_task(db, task)
    await drop_cached(stats_key(current_user.id))
