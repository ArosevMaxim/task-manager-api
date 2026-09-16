import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Frequency(str, enum.Enum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"


class RecurringRule(Base):
    __tablename__ = "recurring_rules"

    id: Mapped[int] = mapped_column(primary_key=True)

    # шаблон будущей задачи
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    duration_minutes: Mapped[int | None] = mapped_column(default=None)

    # расписание
    frequency: Mapped[Frequency] = mapped_column(
        Enum(Frequency, name="recurrence_frequency", native_enum=True)
    )
    weekday: Mapped[int | None] = mapped_column(default=None)
    day_of_month: Mapped[int | None] = mapped_column(default=None)
    hour: Mapped[int] = mapped_column(default=9, server_default="9")
    minute: Mapped[int] = mapped_column(default=0, server_default="0")

    is_active: Mapped[bool] = mapped_column(default=True, server_default="true")
    last_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True, default=None
    )
