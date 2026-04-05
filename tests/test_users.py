import pytest
from httpx import AsyncClient
from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient):
    headers = await register_and_login(client, "viewer")
    resp = await client.get("/api/users/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["role"] == "viewer"


@pytest.mark.asyncio
async def test_admin_can_list_users(client: AsyncClient):
    headers = await register_and_login(client, "admin")
    resp = await client.get("/api/users/", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_viewer_cannot_list_users(client: AsyncClient):
    headers = await register_and_login(client, "viewer")
    resp = await client.get("/api/users/", headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_update_user_role(client: AsyncClient):
    admin_h = await register_and_login(client, "admin")

    reg_resp = await client.post("/api/auth/register", json={
        "name": "Test User", "email": "tuser@example.com",
        "password": "pass1234", "role": "viewer"
    })
    user_id = reg_resp.json()["id"]

    resp = await client.patch(f"/api/users/{user_id}", json={"role": "analyst"}, headers=admin_h)
    assert resp.status_code == 200
    assert resp.json()["role"] == "analyst"


@pytest.mark.asyncio
async def test_admin_can_deactivate_user(client: AsyncClient):
    admin_h = await register_and_login(client, "admin")

    reg_resp = await client.post("/api/auth/register", json={
        "name": "Deactivate Me", "email": "deact@example.com",
        "password": "pass1234", "role": "viewer"
    })
    user_id = reg_resp.json()["id"]

    resp = await client.patch(f"/api/users/{user_id}", json={"is_active": False}, headers=admin_h)
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False            # FIX: field is now is_active not status


@pytest.mark.asyncio
async def test_inactive_user_cannot_login(client: AsyncClient):
    admin_h = await register_and_login(client, "admin")

    reg_resp = await client.post("/api/auth/register", json={
        "name": "Inactive", "email": "inactive@example.com",
        "password": "pass1234", "role": "viewer"
    })
    user_id = reg_resp.json()["id"]
    await client.patch(f"/api/users/{user_id}", json={"is_active": False}, headers=admin_h)

    resp = await client.post("/api/auth/login", json={
        "email": "inactive@example.com", "password": "pass1234"
    })
    assert resp.status_code == 403
