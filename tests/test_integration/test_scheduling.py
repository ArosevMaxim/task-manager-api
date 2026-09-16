from datetime import UTC, datetime, timedelta

from httpx import AsyncClient


def iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


async def test_relative_duration_becomes_due_at(auth_client: AsyncClient):
    created = await auth_client.post(
        "/api/v1/tasks",
        json={"title": "Созвон", "duration_minutes": 60},
    )
    assert created.status_code == 201
    task = created.json()
    assert task["due_at"] is None
    assert task["started_at"] is None

    started = await auth_client.patch(
        f"/api/v1/tasks/{task['id']}", json={"status": "in_progress"}
    )
    assert started.status_code == 200
    data = started.json()

    assert data["started_at"] is not None
    assert data["due_at"] is not None

    started_at = datetime.fromisoformat(data["started_at"])
    due_at = datetime.fromisoformat(data["due_at"])
    assert abs((due_at - started_at) - timedelta(minutes=60)) < timedelta(seconds=5)


async def test_done_sets_completed_at(auth_client: AsyncClient):
    created = await auth_client.post("/api/v1/tasks", json={"title": "Отчёт"})
    task_id = created.json()["id"]

    await auth_client.patch(f"/api/v1/tasks/{task_id}", json={"status": "in_progress"})
    done = await auth_client.patch(f"/api/v1/tasks/{task_id}", json={"status": "done"})

    data = done.json()
    assert data["completed_at"] is not None
    assert data["started_at"] is not None


async def test_back_to_todo_clears_timestamps(auth_client: AsyncClient):
    created = await auth_client.post("/api/v1/tasks", json={"title": "Черновик"})
    task_id = created.json()["id"]

    await auth_client.patch(f"/api/v1/tasks/{task_id}", json={"status": "done"})
    back = await auth_client.patch(f"/api/v1/tasks/{task_id}", json={"status": "todo"})

    data = back.json()
    assert data["started_at"] is None
    assert data["completed_at"] is None


async def test_repeated_status_is_idempotent(auth_client: AsyncClient):
    created = await auth_client.post("/api/v1/tasks", json={"title": "Задача"})
    task_id = created.json()["id"]

    first = await auth_client.patch(
        f"/api/v1/tasks/{task_id}", json={"status": "in_progress"}
    )
    second = await auth_client.patch(
        f"/api/v1/tasks/{task_id}", json={"status": "in_progress"}
    )

    assert first.json()["started_at"] == second.json()["started_at"]


async def test_is_overdue_computed(auth_client: AsyncClient):
    past = datetime.now(UTC) - timedelta(hours=2)
    future = datetime.now(UTC) + timedelta(days=1)

    overdue = await auth_client.post(
        "/api/v1/tasks", json={"title": "Просрочена", "due_at": iso(past)}
    )
    assert overdue.json()["is_overdue"] is True

    upcoming = await auth_client.post(
        "/api/v1/tasks", json={"title": "Впереди", "due_at": iso(future)}
    )
    assert upcoming.json()["is_overdue"] is False


async def test_done_task_is_never_overdue(auth_client: AsyncClient):
    past = datetime.now(UTC) - timedelta(hours=2)
    created = await auth_client.post(
        "/api/v1/tasks", json={"title": "Закрыта поздно", "due_at": iso(past)}
    )
    task_id = created.json()["id"]

    done = await auth_client.patch(f"/api/v1/tasks/{task_id}", json={"status": "done"})
    assert done.json()["is_overdue"] is False


async def test_due_at_and_duration_conflict(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/tasks",
        json={
            "title": "Спорная",
            "due_at": iso(datetime.now(UTC) + timedelta(days=1)),
            "duration_minutes": 60,
        },
    )
    assert response.status_code == 422


async def test_start_after_due_rejected(auth_client: AsyncClient):
    now = datetime.now(UTC)
    response = await auth_client.post(
        "/api/v1/tasks",
        json={
            "title": "Задом наперёд",
            "start_at": iso(now + timedelta(days=2)),
            "due_at": iso(now + timedelta(days=1)),
        },
    )
    assert response.status_code == 422


async def test_overdue_filter(auth_client: AsyncClient):
    now = datetime.now(UTC)
    await auth_client.post(
        "/api/v1/tasks",
        json={"title": "Просрочена", "due_at": iso(now - timedelta(hours=1))},
    )
    await auth_client.post(
        "/api/v1/tasks",
        json={"title": "Впереди", "due_at": iso(now + timedelta(days=1))},
    )

    response = await auth_client.get("/api/v1/tasks?overdue=true")
    data = response.json()

    assert len(data) == 1
    assert data[0]["title"] == "Просрочена"


async def test_stats_counts_overdue(auth_client: AsyncClient):
    now = datetime.now(UTC)
    await auth_client.post(
        "/api/v1/tasks", json={"title": "A", "due_at": iso(now - timedelta(hours=1))}
    )
    await auth_client.post("/api/v1/tasks", json={"title": "B"})

    stats = (await auth_client.get("/api/v1/tasks/stats")).json()

    assert stats["total"] == 2
    assert stats["todo"] == 2
    assert stats["overdue"] == 1
