from uuid import UUID

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.notification import Notification
from app.models.outbox_event import OutboxEvent


async def register(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": f"Tenant {email}",
            "email": email,
            "password": "secure-password",
        },
    )
    assert response.status_code == 201
    return response.json()["access_token"]


async def invite_member(
    client: AsyncClient,
    project_id: str,
    owner_token: str,
    email: str,
    role: str,
) -> str:
    invitation = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"email": email, "role": role},
    )
    assert invitation.status_code == 201
    registration = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": f"Organization {email}",
            "email": email,
            "password": "secure-password",
            "invitation_token": invitation.json()["token"],
        },
    )
    assert registration.status_code == 201
    return registration.json()["access_token"]


@pytest.mark.asyncio
async def test_commercial_chain_enforces_roles_and_emits_atomic_events(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    main_token = await register(client, "chain-main@example.com")
    main_headers = {"Authorization": f"Bearer {main_token}"}
    project_response = await client.post(
        "/api/projects",
        headers=main_headers,
        json={
            "name": "Commercial Chain Test",
            "reference": "CCT-001",
            "original_contract_sum": "1000000.00",
            "retention_percentage": "5.00",
        },
    )
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]
    qs_token = await invite_member(
        client,
        project_id,
        main_token,
        "chain-qs@example.com",
        "quantity_surveyor",
    )
    subcontractor_token = await invite_member(
        client,
        project_id,
        main_token,
        "chain-sub@example.com",
        "subcontractor",
    )
    qs_headers = {"Authorization": f"Bearer {qs_token}"}
    sub_headers = {"Authorization": f"Bearer {subcontractor_token}"}

    document = await client.post(
        f"/api/projects/{project_id}/documents",
        headers=main_headers,
        json={
            "title": "Foundation drawing",
            "file_url": "https://example.com/foundation.pdf",
        },
    )
    assert document.status_code == 201
    rfi = await client.post(
        f"/api/projects/{project_id}/rfis",
        headers=sub_headers,
        json={
            "document_id": document.json()["id"],
            "title": "Clarify founding level",
            "description": "Confirm the level at grid B4.",
        },
    )
    assert rfi.status_code == 201

    instruction = await client.post(
        f"/api/projects/{project_id}/instructions",
        headers=main_headers,
        json={
            "reference_number": "SI-001",
            "title": "Change foundation depth",
            "details": "Proceed to the revised founding depth.",
            "linked_rfi_id": rfi.json()["id"],
        },
    )
    assert instruction.status_code == 201
    instruction_id = instruction.json()["id"]
    assert (
        await client.patch(
            f"/api/projects/{project_id}/instructions/{instruction_id}",
            headers=sub_headers,
            json={"status": "acknowledged"},
        )
    ).json()["status"] == "acknowledged"

    variation = await client.post(
        f"/api/projects/{project_id}/variations",
        headers=sub_headers,
        json={
            "variation_number": "VO-001",
            "title": "Additional excavation",
            "description": "Additional excavation to revised depth.",
            "claimed_amount": "120.00",
            "source_instruction_id": instruction_id,
            "source_rfi_id": rfi.json()["id"],
        },
    )
    assert variation.status_code == 201
    variation_id = variation.json()["id"]
    assert variation.json()["status"] == "proposed"

    rejected_transition = await client.patch(
        f"/api/projects/{project_id}/variations/{variation_id}",
        headers=sub_headers,
        json={"status": "approved"},
    )
    assert rejected_transition.status_code == 409
    assert (
        await client.patch(
            f"/api/projects/{project_id}/variations/{variation_id}",
            headers=sub_headers,
            json={"status": "submitted"},
        )
    ).json()["status"] == "submitted"
    assert (
        await client.patch(
            f"/api/projects/{project_id}/variations/{variation_id}",
            headers=qs_headers,
            json={"status": "under_review"},
        )
    ).json()["status"] == "under_review"
    assert (
        await client.patch(
            f"/api/projects/{project_id}/variations/{variation_id}",
            headers=qs_headers,
            json={"status": "assessed", "assessed_amount": "100.00"},
        )
    ).json()["status"] == "assessed"
    assert (
        await client.patch(
            f"/api/projects/{project_id}/variations/{variation_id}",
            headers=sub_headers,
            json={"status": "approved"},
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/api/projects/{project_id}/variations/{variation_id}",
            headers=main_headers,
            json={"status": "approved"},
        )
    ).json()["status"] == "approved"
    assert (
        await client.patch(
            f"/api/projects/{project_id}/variations/{variation_id}",
            headers=qs_headers,
            json={"status": "certified", "certified_amount": "80.00"},
        )
    ).json()["status"] == "certified"

    application = await client.post(
        f"/api/projects/{project_id}/payment-applications",
        headers=main_headers,
        json={
            "application_number": "PA-001",
            "period_start": "2026-12-01",
            "period_end": "2026-12-31",
            "claimed_amount": "1000.00",
        },
    )
    assert application.status_code == 201
    application_id = application.json()["id"]
    assert (
        await client.patch(
            f"/api/projects/{project_id}/payment-applications/{application_id}",
            headers=qs_headers,
            json={"status": "under_review"},
        )
    ).json()["status"] == "under_review"
    certificate = await client.post(
        f"/api/projects/{project_id}/payment-certificates",
        headers=qs_headers,
        json={
            "payment_application_id": application_id,
            "certificate_number": "PC-001",
            "certified_amount": "900.00",
        },
    )
    assert certificate.status_code == 201
    assert certificate.json()["retention_amount"] == "45.00"

    summary = await client.get(
        f"/api/projects/{project_id}/commercial-summary",
        headers=main_headers,
    )
    assert summary.status_code == 200
    assert summary.json()["original_contract_sum"] == "1000000.00"
    assert summary.json()["approved_variations"] == "100.00"
    assert summary.json()["revised_contract_sum"] == "1000100.00"
    assert summary.json()["certified_to_date"] == "900.00"
    assert summary.json()["retention_held"] == "45.00"
    assert summary.json()["open_rfis_count"] == 1
    assert summary.json()["pending_instructions_count"] == 0

    async with session_factory() as session:
        events = (
            await session.scalars(
                select(OutboxEvent).where(
                    OutboxEvent.aggregate_type.in_(
                        {"instruction", "variation", "payment_application", "payment_certificate"},
                    ),
                ),
            )
        ).all()
        event_types = {event.event_type for event in events}
        assert {
            "instruction.issued",
            "instruction.acknowledged",
            "variation.proposed",
            "variation.submitted",
            "variation.under_review",
            "variation.assessed",
            "variation.approved",
            "variation.certified",
            "payment_application.submitted",
            "payment_application.under_review",
            "payment_application.certified",
            "payment_certificate.issued",
        }.issubset(event_types)
        certified_event = next(
            event for event in events if event.event_type == "variation.certified"
        )
        assert certified_event.actor_role == "quantity_surveyor"
        assert certified_event.payload["status_before"] == "approved"
        assert certified_event.payload["status_after"] == "certified"
        assert certified_event.payload["certified_amount"] == "80.00"
        assert await session.scalar(
            select(Notification.id).where(
                Notification.project_id == UUID(project_id),
            ),
        ) is not None


@pytest.mark.asyncio
async def test_commercial_endpoints_are_project_isolated(
    client: AsyncClient,
) -> None:
    owner_token = await register(client, "isolation-owner@example.com")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    project = await client.post(
        "/api/projects",
        headers=owner_headers,
        json={"name": "Private commercial project", "reference": "PCP-001"},
    )
    outsider_token = await register(client, "isolation-outsider@example.com")
    outsider_headers = {"Authorization": f"Bearer {outsider_token}"}
    project_id = project.json()["id"]

    for endpoint in (
        "instructions",
        "variations",
        "payment-applications",
        "payment-certificates",
        "commercial-summary",
    ):
        response = await client.get(
            f"/api/projects/{project_id}/{endpoint}",
            headers=outsider_headers,
        )
        assert response.status_code == 404
    assert (await client.get("/api/notifications", headers=outsider_headers)).json() == []

