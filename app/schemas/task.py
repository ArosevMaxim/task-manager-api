from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.models.task import TaskStatus


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus = TaskStatus.todo
    start_at: datetime | None = None
    due_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=60 * 24 * 365)
    category_id: int | None = None

    @model_validator(mode="after")
    def check_dates(self) -> "TaskCreate":
        if self.start_at and self.due_at and self.start_at >= self.due_at:
            raise ValueError("Начало должно быть раньше срока")
        if self.due_at and self.duration_minutes:
            raise ValueError("Укажите либо крайний срок, либо длительность")
        return self


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None
    start_at: datetime | None = None
    due_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=60 * 24 * 365)
    category_id: int | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    start_at: datetime | None
    due_at: datetime | None
    duration_minutes: int | None
    started_at: datetime | None
    completed_at: datetime | None
    category_id: int | None
    recurring_rule_id: int | None
    created_at: datetime
    updated_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_overdue(self) -> bool:
        if self.status is TaskStatus.done or self.due_at is None:
            return False
        due = self.due_at
        if due.tzinfo is None:
            due = due.replace(tzinfo=UTC)
        return due < datetime.now(UTC)


class TaskStats(BaseModel):
    todo: int = 0
    in_progress: int = 0
    done: int = 0
    overdue: int = 0
    total: int = 0
