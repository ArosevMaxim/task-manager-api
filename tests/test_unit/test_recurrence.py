from datetime import UTC, datetime

from app.crud.recurring import previous_occurrence
from app.models.recurring import Frequency, RecurringRule


def rule(**kwargs) -> RecurringRule:
    defaults = {"title": "x", "hour": 9, "minute": 0, "user_id": 1}
    return RecurringRule(**{**defaults, **kwargs})


def moment(*args) -> datetime:
    return datetime(*args, tzinfo=UTC)


def test_daily_today_if_hour_passed():
    result = previous_occurrence(
        rule(frequency=Frequency.daily), moment(2026, 9, 16, 14)
    )
    assert result == moment(2026, 9, 16, 9)


def test_daily_yesterday_if_hour_not_reached():
    result = previous_occurrence(
        rule(frequency=Frequency.daily), moment(2026, 9, 16, 7)
    )
    assert result == moment(2026, 9, 15, 9)


def test_weekly_same_day():
    # 16 сентября 2026 — среда (weekday == 2)
    result = previous_occurrence(
        rule(frequency=Frequency.weekly, weekday=2), moment(2026, 9, 16, 14)
    )
    assert result == moment(2026, 9, 16, 9)


def test_weekly_previous_week():
    # правило на пятницу, сейчас среда → прошлая пятница
    result = previous_occurrence(
        rule(frequency=Frequency.weekly, weekday=4), moment(2026, 9, 16, 14)
    )
    assert result == moment(2026, 9, 11, 9)


def test_monthly_previous_month():
    result = previous_occurrence(
        rule(frequency=Frequency.monthly, day_of_month=25), moment(2026, 9, 16, 14)
    )
    assert result == moment(2026, 8, 25, 9)
