import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.outbox_event import OutboxEvent


@pytest.mark.asyncio
async def test_register_and_login_create_tenant_admin_and_outbox_events(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    registration = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": "North Build",
            "email": "admin@example.com",
            "password": "secure-password",
        },
    )
    assert registration.status_code == 201
    user = registration.json()["user"]
    assert user["role"] == "org_admin"
    assert user["email"] == "admin@example.com"

    token = registration.json()["access_token"]
    me = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]

    login = await client.post(
        "/api/auth/login",
        json={
            "email": "ADMIN@example.com",
            "password": "secure-password",
        },
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == user["id"]

    invalid_login = await client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "wrong-password"},
    )
    assert invalid_login.status_code == 401

    async with session_factory() as session:
        event_types = set(
            await session.scalars(select(OutboxEvent.event_type)),
        )
        assert event_types == {"tenant.created", "user.registered"}


@pytest.mark.asyncio
async def test_duplicate_email_registration_is_rejected(client: AsyncClient) -> None:
    payload = {
        "tenant_name": "First Tenant",
        "email": "same@example.com",
        "password": "secure-password",
    }
    assert (await client.post("/api/auth/register", json=payload)).status_code == 201
    duplicate = await client.post(
        "/api/auth/register",
        json={**payload, "tenant_name": "Second Tenant"},
    )
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_protected_auth_endpoint_rejects_missing_or_invalid_token(
    client: AsyncClient,
) -> None:
    assert (await client.get("/api/auth/me")).status_code == 401
    assert (
        await client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer not-a-token"},
        )
    ).status_code == 401
