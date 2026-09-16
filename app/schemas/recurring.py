from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.recurring import Frequency


class RecurringRuleCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=60 * 24 * 365)
    frequency: Frequency
    weekday: int | None = Field(default=None, ge=0, le=6)
    day_of_month: int | None = Field(default=None, ge=1, le=28)
    hour: int = Field(default=9, ge=0, le=23)
    minute: int = Field(default=0, ge=0, le=59)
    category_id: int | None = None

    @model_validator(mode="after")
    def check_schedule(self) -> "RecurringRuleCreate":
        if self.frequency is Frequency.weekly and self.weekday is None:
            raise ValueError("Для еженедельного повторения укажите день недели")
        if self.frequency is Frequency.monthly and self.day_of_month is None:
            raise ValueError("Для ежемесячного повторения укажите число")
        return self


class RecurringRuleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=60 * 24 * 365)
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)
    is_active: bool | None = None
    category_id: int | None = None


class RecurringRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    duration_minutes: int | None
    frequency: Frequency
    weekday: int | None
    day_of_month: int | None
    hour: int
    minute: int
    is_active: bool
    last_run_at: datetime | None
    category_id: int | None
