"""Authentication API tests."""

import pytest
from httpx import AsyncClient

from app.models.user import User


@pytest.mark.asyncio
async def test_health():
    from httpx import ASGITransport

    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_login_and_me(client: AsyncClient, superuser: User):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": superuser.email, "password": "TestPass!12345"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert "access_token" in body["data"]

    token = body["data"]["access_token"]
    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["data"]["email"] == superuser.email


@pytest.mark.asyncio
async def test_login_invalid(client: AsyncClient, superuser: User):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": superuser.email, "password": "wrong-password"},
    )
    assert response.status_code == 401
