"""
Shared test fixtures.
Uses mongomock-motor so tests need no real MongoDB instance.
Install: pip install mongomock-motor
"""
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.models.user import User
from app.models.transaction import Transaction


@pytest_asyncio.fixture(autouse=True)
async def init_db():
    from mongomock_motor import AsyncMongoMockClient
    from beanie import init_beanie
    client = AsyncMongoMockClient()
    await init_beanie(
        database=client["test_finance_db"],
        document_models=[User, Transaction],
    )
    yield


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


async def register_and_login(client: AsyncClient, role: str = "admin") -> dict:
    email = f"{role}@test.com"
    await client.post("/api/auth/register", json={
        "name": role.capitalize(),
        "email": email,
        "password": "password123",
        "role": role,
    })
    resp = await client.post("/api/auth/login", json={
        "email": email,
        "password": "password123",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
