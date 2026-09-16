from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.recurring import Frequency, RecurringRule
from app.models.task import Task, TaskStatus
from app.schemas.recurring import RecurringRuleCreate, RecurringRuleUpdate


def _now() -> datetime:
    return datetime.now(UTC)


async def get_rules(db: AsyncSession, user_id: int) -> list[RecurringRule]:
    result = await db.execute(
        select(RecurringRule)
        .where(RecurringRule.user_id == user_id)
        .order_by(RecurringRule.created_at.desc())
    )
    return list(result.scalars().all())


async def get_rule(
    db: AsyncSession, rule_id: int, user_id: int
) -> RecurringRule | None:
    result = await db.execute(
        select(RecurringRule).where(
            RecurringRule.id == rule_id, RecurringRule.user_id == user_id
        )
    )
    return result.scalar_one_or_none()


async def create_rule(
    db: AsyncSession, rule_in: RecurringRuleCreate, user_id: int
) -> RecurringRule:
    rule = RecurringRule(**rule_in.model_dump(), user_id=user_id)
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


async def update_rule(
    db: AsyncSession, rule: RecurringRule, rule_in: RecurringRuleUpdate
) -> RecurringRule:
    for field, value in rule_in.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    await db.commit()
    await db.refresh(rule)
    return rule


async def delete_rule(db: AsyncSession, rule: RecurringRule) -> None:
    await db.delete(rule)
    await db.commit()


# ---------- расписание ----------


def previous_occurrence(rule: RecurringRule, now: datetime) -> datetime | None:
    """Последний момент, когда правило должно было сработать, не позже now."""
    candidate = now.replace(hour=rule.hour, minute=rule.minute, second=0, microsecond=0)

    if rule.frequency is Frequency.daily:
        if candidate > now:
            candidate -= timedelta(days=1)
        return candidate

    if rule.frequency is Frequency.weekly:
        assert rule.weekday is not None
        shift = (now.weekday() - rule.weekday) % 7
        candidate -= timedelta(days=shift)
        if candidate > now:
            candidate -= timedelta(days=7)
        return candidate

    if rule.frequency is Frequency.monthly:
        assert rule.day_of_month is not None
        candidate = candidate.replace(day=rule.day_of_month)
        if candidate > now:
            first_of_month = candidate.replace(day=1)
            candidate = (first_of_month - timedelta(days=1)).replace(
                day=rule.day_of_month,
                hour=rule.hour,
                minute=rule.minute,
                second=0,
                microsecond=0,
            )
        return candidate

    raise ValueError(f"Неизвестная периодичность: {rule.frequency}")


async def spawn_due_tasks(db: AsyncSession, now: datetime | None = None) -> int:
    """Создать задачи по всем правилам, срок которых наступил. Возвращает количество."""
    now = now or _now()

    result = await db.execute(
        select(RecurringRule).where(RecurringRule.is_active.is_(True))
    )
    rules = list(result.scalars().all())

    created = 0
    for rule in rules:
        occurrence = previous_occurrence(rule, now)
        if occurrence is None:
            continue

        # правило уже отрабатывало в этом периоде — пропускаем
        if rule.last_run_at is not None and rule.last_run_at >= occurrence:
            continue

        task = Task(
            title=rule.title,
            description=rule.description,
            duration_minutes=rule.duration_minutes,
            start_at=occurrence,
            status=TaskStatus.todo,
            user_id=rule.user_id,
            category_id=rule.category_id,
            recurring_rule_id=rule.id,
        )
        if rule.duration_minutes is not None:
            task.due_at = occurrence + timedelta(minutes=rule.duration_minutes)

        db.add(task)
        rule.last_run_at = occurrence
        created += 1

    if created:
        await db.commit()

    return created
