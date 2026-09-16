from httpx import AsyncClient


async def test_create_weekly_rule(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/recurring",
        json={"title": "Планёрка", "frequency": "weekly", "weekday": 0, "hour": 12},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["weekday"] == 0
    assert data["is_active"] is True
    assert data["last_run_at"] is None


async def test_weekly_without_weekday_rejected(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/recurring", json={"title": "Планёрка", "frequency": "weekly"}
    )
    assert response.status_code == 422


async def test_monthly_without_day_rejected(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/recurring", json={"title": "Отчёт", "frequency": "monthly"}
    )
    assert response.status_code == 422


async def test_day_of_month_capped_at_28(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/recurring",
        json={"title": "Отчёт", "frequency": "monthly", "day_of_month": 31},
    )
    assert response.status_code == 422


async def test_deactivate_rule(auth_client: AsyncClient):
    created = await auth_client.post(
        "/api/v1/recurring", json={"title": "Зарядка", "frequency": "daily"}
    )
    rule_id = created.json()["id"]

    updated = await auth_client.patch(
        f"/api/v1/recurring/{rule_id}", json={"is_active": False}
    )
    assert updated.json()["is_active"] is False


async def test_rules_are_private(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "password12345"},
    )
    a_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "a@example.com", "password": "password12345"},
    )
    a_headers = {"Authorization": f"Bearer {a_login.json()['access_token']}"}

    created = await client.post(
        "/api/v1/recurring",
        json={"title": "Личное", "frequency": "daily"},
        headers=a_headers,
    )
    rule_id = created.json()["id"]

    await client.post(
        "/api/v1/auth/register",
        json={"email": "b@example.com", "password": "password12345"},
    )
    b_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "b@example.com", "password": "password12345"},
    )
    b_headers = {"Authorization": f"Bearer {b_login.json()['access_token']}"}

    assert (await client.get("/api/v1/recurring", headers=b_headers)).json() == []
    assert (
        await client.patch(
            f"/api/v1/recurring/{rule_id}",
            json={"title": "Взломано"},
            headers=b_headers,
        )
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/recurring/{rule_id}", headers=b_headers)
    ).status_code == 404
