import pytest
from httpx import AsyncClient
from tests.conftest import register_and_login


SAMPLE_TX = {
    "amount": 5000.00,
    "type": "income",
    "category": "salary",
    "date": "2024-03-15T00:00:00",
    "notes": "March salary",
}


@pytest.mark.asyncio
async def test_admin_can_create_transaction(client: AsyncClient):
    headers = await register_and_login(client, "admin")
    resp = await client.post("/api/transactions/", json=SAMPLE_TX, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["amount"] == 5000.00
    assert data["type"] == "income"


@pytest.mark.asyncio
async def test_viewer_cannot_create_transaction(client: AsyncClient):
    headers = await register_and_login(client, "viewer")
    resp = await client.post("/api/transactions/", json=SAMPLE_TX, headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_analyst_cannot_create_transaction(client: AsyncClient):
    headers = await register_and_login(client, "analyst")
    resp = await client.post("/api/transactions/", json=SAMPLE_TX, headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_analyst_can_list_transactions(client: AsyncClient):
    admin_h = await register_and_login(client, "admin")
    await client.post("/api/transactions/", json=SAMPLE_TX, headers=admin_h)

    analyst_h = await register_and_login(client, "analyst")
    resp = await client.get("/api/transactions/", headers=analyst_h)
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


@pytest.mark.asyncio
async def test_viewer_cannot_list_transactions(client: AsyncClient):
    headers = await register_and_login(client, "viewer")
    resp = await client.get("/api/transactions/", headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_filter_by_type(client: AsyncClient):
    admin_h = await register_and_login(client, "admin")
    await client.post("/api/transactions/", json=SAMPLE_TX, headers=admin_h)
    await client.post("/api/transactions/", json={**SAMPLE_TX, "type": "expense", "category": "food"}, headers=admin_h)

    resp = await client.get("/api/transactions/?type=income", headers=admin_h)
    data = resp.json()
    assert all(t["type"] == "income" for t in data["data"])


@pytest.mark.asyncio
async def test_admin_can_update_transaction(client: AsyncClient):
    headers = await register_and_login(client, "admin")
    create_resp = await client.post("/api/transactions/", json=SAMPLE_TX, headers=headers)
    tx_id = create_resp.json()["id"]

    resp = await client.patch(f"/api/transactions/{tx_id}", json={"amount": 6000.00}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["amount"] == 6000.00


@pytest.mark.asyncio
async def test_admin_can_soft_delete_transaction(client: AsyncClient):
    headers = await register_and_login(client, "admin")
    create_resp = await client.post("/api/transactions/", json=SAMPLE_TX, headers=headers)
    tx_id = create_resp.json()["id"]

    del_resp = await client.delete(f"/api/transactions/{tx_id}", headers=headers)
    assert del_resp.status_code == 200                  # FIX: 200 not 204

    list_resp = await client.get("/api/transactions/", headers=headers)
    ids = [t["id"] for t in list_resp.json()["data"]]
    assert tx_id not in ids


@pytest.mark.asyncio
async def test_invalid_amount_rejected(client: AsyncClient):
    headers = await register_and_login(client, "admin")
    resp = await client.post("/api/transactions/", json={**SAMPLE_TX, "amount": -100}, headers=headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_unauthenticated_request_rejected(client: AsyncClient):
    resp = await client.get("/api/transactions/")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_pagination(client: AsyncClient):
    headers = await register_and_login(client, "admin")
    for i in range(5):
        await client.post("/api/transactions/", json={**SAMPLE_TX, "amount": float(100 + i)}, headers=headers)

    resp = await client.get("/api/transactions/?page=1&page_size=2", headers=headers)
    data = resp.json()
    assert len(data["data"]) == 2
    assert data["total"] == 5
