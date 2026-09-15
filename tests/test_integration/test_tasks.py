from httpx import AsyncClient


async def test_create_task(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/tasks", json={"title": "Buy milk"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Buy milk"
    assert data["status"] == "todo"
    assert data["category_id"] is None


async def test_create_task_requires_auth(client: AsyncClient):
    response = await client.post("/api/v1/tasks", json={"title": "Buy milk"})

    assert response.status_code == 401


async def test_create_task_empty_title(auth_client: AsyncClient):
    response = await auth_client.post("/api/v1/tasks", json={"title": ""})

    assert response.status_code == 422


async def test_list_tasks(auth_client: AsyncClient):
    await auth_client.post("/api/v1/tasks", json={"title": "First"})
    await auth_client.post("/api/v1/tasks", json={"title": "Second"})

    response = await auth_client.get("/api/v1/tasks")

    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_filter_tasks_by_status(auth_client: AsyncClient):
    await auth_client.post("/api/v1/tasks", json={"title": "Todo task"})
    await auth_client.post(
        "/api/v1/tasks", json={"title": "Done task", "status": "done"}
    )

    response = await auth_client.get("/api/v1/tasks?status=done")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "Done task"


async def test_patch_keeps_other_fields(auth_client: AsyncClient):
    created = await auth_client.post(
        "/api/v1/tasks",
        json={"title": "Original", "description": "Some description"},
    )
    task_id = created.json()["id"]

    response = await auth_client.patch(
        f"/api/v1/tasks/{task_id}", json={"status": "done"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "done"
    assert data["title"] == "Original"
    assert data["description"] == "Some description"


async def test_delete_task(auth_client: AsyncClient):
    created = await auth_client.post("/api/v1/tasks", json={"title": "Temporary"})
    task_id = created.json()["id"]

    response = await auth_client.delete(f"/api/v1/tasks/{task_id}")
    assert response.status_code == 204

    response = await auth_client.get(f"/api/v1/tasks/{task_id}")
    assert response.status_code == 404


async def test_task_not_found(auth_client: AsyncClient):
    response = await auth_client.get("/api/v1/tasks/9999")

    assert response.status_code == 404


async def test_task_stats(auth_client: AsyncClient):
    await auth_client.post("/api/v1/tasks", json={"title": "A"})
    await auth_client.post("/api/v1/tasks", json={"title": "B"})
    await auth_client.post("/api/v1/tasks", json={"title": "C", "status": "done"})

    response = await auth_client.get("/api/v1/tasks/stats")

    assert response.status_code == 200
    data = response.json()
    assert data["todo"] == 2
    assert data["done"] == 1
    assert data["in_progress"] == 0
    assert data["total"] == 3


async def test_user_cannot_see_others_tasks(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "password12345"},
    )
    alice_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "alice@example.com", "password": "password12345"},
    )
    alice_token = alice_login.json()["access_token"]

    created = await client.post(
        "/api/v1/tasks",
        json={"title": "Alice's secret"},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    alice_task_id = created.json()["id"]

    await client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "password": "password12345"},
    )
    bob_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "bob@example.com", "password": "password12345"},
    )
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    list_response = await client.get("/api/v1/tasks", headers=bob_headers)
    assert list_response.json() == []

    read_response = await client.get(
        f"/api/v1/tasks/{alice_task_id}", headers=bob_headers
    )
    assert read_response.status_code == 404

    patch_response = await client.patch(
        f"/api/v1/tasks/{alice_task_id}",
        json={"title": "Hacked"},
        headers=bob_headers,
    )
    assert patch_response.status_code == 404

    delete_response = await client.delete(
        f"/api/v1/tasks/{alice_task_id}", headers=bob_headers
    )
    assert delete_response.status_code == 404