import pytest
from httpx import AsyncClient
from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_viewer_can_access_dashboard(client: AsyncClient):
    headers = await register_and_login(client, "viewer")
    resp = await client.get("/api/dashboard/summary", headers=headers)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_dashboard_summary_structure(client: AsyncClient):
    admin_h = await register_and_login(client, "admin")

    txs = [
        {"amount": 10000, "type": "income",  "category": "salary",    "date": "2024-01-15T00:00:00"},
        {"amount": 2000,  "type": "expense", "category": "rent",      "date": "2024-01-20T00:00:00"},
        {"amount": 500,   "type": "expense", "category": "food",      "date": "2024-01-25T00:00:00"},
        {"amount": 3000,  "type": "income",  "category": "freelance", "date": "2024-02-10T00:00:00"},
    ]
    for tx in txs:
        await client.post("/api/transactions/", json=tx, headers=admin_h)

    resp = await client.get("/api/dashboard/summary", headers=admin_h)
    assert resp.status_code == 200
    body = resp.json()

    assert "summary" in body
    assert "category_breakdown" in body
    assert "monthly_trend" in body
    assert "recent_activity" in body

    s = body["summary"]
    assert s["total_income"] == 13000.0
    assert s["total_expenses"] == 2500.0
    assert s["net_balance"] == 10500.0
    assert s["transaction_count"] == 4


@pytest.mark.asyncio
async def test_dashboard_date_filter(client: AsyncClient):
    admin_h = await register_and_login(client, "admin")
    txs = [
        {"amount": 1000, "type": "income", "category": "salary", "date": "2024-01-10T00:00:00"},
        {"amount": 2000, "type": "income", "category": "salary", "date": "2024-06-10T00:00:00"},
    ]
    for tx in txs:
        await client.post("/api/transactions/", json=tx, headers=admin_h)

    resp = await client.get(
        "/api/dashboard/summary?date_from=2024-06-01&date_to=2024-06-30",
        headers=admin_h,
    )
    body = resp.json()
    assert body["summary"]["total_income"] == 2000.0
    assert body["summary"]["transaction_count"] == 1


@pytest.mark.asyncio
async def test_unauthenticated_dashboard_rejected(client: AsyncClient):
    resp = await client.get("/api/dashboard/summary")
    assert resp.status_code == 401
