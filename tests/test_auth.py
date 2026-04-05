import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    resp = await client.post("/api/auth/register", json={
        "name": "Alice",
        "email": "alice@example.com",
        "password": "secret123",
        "role": "viewer",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == "viewer"
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {"name": "Bob", "email": "bob@example.com", "password": "pass123", "role": "viewer"}
    await client.post("/api/auth/register", json=payload)
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_register_short_password(client: AsyncClient):
    resp = await client.post("/api/auth/register", json={
        "name": "Carol", "email": "carol@example.com", "password": "abc", "role": "viewer"
    })
    assert resp.status_code == 422                      # FIX: validator now enforces min 6 chars


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    await client.post("/api/auth/register", json={
        "name": "Dave", "email": "dave@example.com", "password": "pass1234", "role": "admin"
    })
    resp = await client.post("/api/auth/login", json={
        "email": "dave@example.com", "password": "pass1234"
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    await client.post("/api/auth/register", json={
        "name": "Eve", "email": "eve@example.com", "password": "correct", "role": "viewer"
    })
    resp = await client.post("/api/auth/login", json={
        "email": "eve@example.com", "password": "wrong"
    })
    assert resp.status_code == 401
