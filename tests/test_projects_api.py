from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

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


@pytest.mark.asyncio
async def test_project_creation_is_tenant_scoped_and_emits_outbox_event(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    token = await register(client, "builder@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    created = await client.post(
        "/api/projects",
        headers=headers,
        json={"name": "Harbour Upgrade", "reference": "HU-001"},
    )
    assert created.status_code == 201
    project = created.json()
    assert project["role"] == "main_contractor"
    assert project["status"] == "active"

    projects = await client.get("/api/projects", headers=headers)
    assert projects.status_code == 200
    assert [item["id"] for item in projects.json()] == [project["id"]]

    details = await client.get(
        f"/api/projects/{project['id']}",
        headers=headers,
    )
    assert details.status_code == 200
    assert details.json()["documents"] == []
    assert details.json()["rfis"] == []

    async with session_factory() as session:
        event_types = set(
            await session.scalars(select(OutboxEvent.event_type)),
        )
    assert "project.created" in event_types


@pytest.mark.asyncio
async def test_project_endpoints_reject_non_members_and_other_tenants(
    client: AsyncClient,
) -> None:
    owner_token = await register(client, "owner@example.com")
    other_tenant_token = await register(client, "other@example.com")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    outsider_headers = {"Authorization": f"Bearer {other_tenant_token}"}
    project = await client.post(
        "/api/projects",
        headers=owner_headers,
        json={"name": "Private Works", "reference": "PW-001"},
    )
    project_id = project.json()["id"]

    assert (
        await client.get(
            "/api/projects",
            headers=outsider_headers,
        )
    ).json() == []
    assert (
        await client.get(
            f"/api/projects/{project_id}",
            headers=outsider_headers,
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/projects/{project_id}/documents",
            headers=outsider_headers,
            json={
                "title": "Unauthorised",
                "file_url": "https://example.com/unauthorised.pdf",
            },
        )
    ).status_code == 404

    assert (
        await client.get(
            f"/api/projects/{uuid4()}",
            headers=owner_headers,
        )
    ).status_code == 404


@pytest.mark.asyncio
async def test_project_documents_rf_is_and_outbox_complete_full_loop(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    token = await register(client, "documents@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project_response = await client.post(
        "/api/projects",
        headers=headers,
        json={"name": "Station Refurbishment", "reference": "SR-010"},
    )
    project_id = project_response.json()["id"]

    document_response = await client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        json={
            "title": "Structural Plans",
            "file_url": "https://files.example.com/structural-plans.pdf",
        },
    )
    assert document_response.status_code == 201
    document = document_response.json()
    assert document["revision"] == 1
    assert document["status"] == "current"

    rfi_response = await client.post(
        f"/api/projects/{project_id}/rfis",
        headers=headers,
        json={
            "document_id": document["id"],
            "title": "Clarify beam specification",
            "description": "Confirm the grade shown on drawing S-101.",
        },
    )
    assert rfi_response.status_code == 201
    assert rfi_response.json()["status"] == "open"

    project_detail = await client.get(
        f"/api/projects/{project_id}",
        headers=headers,
    )
    assert len(project_detail.json()["documents"]) == 1
    assert len(project_detail.json()["rfis"]) == 1

    async with session_factory() as session:
        types = set(await session.scalars(select(OutboxEvent.event_type)))
        assert {
            "tenant.created",
            "user.registered",
            "project.created",
            "document.created",
            "rfi.created",
        }.issubset(types)


@pytest.mark.asyncio
async def test_rfi_cannot_reference_document_from_another_project(
    client: AsyncClient,
) -> None:
    token = await register(client, "rfi@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project_ids = []
    for name in ("Project One", "Project Two"):
        created = await client.post(
            "/api/projects",
            headers=headers,
            json={"name": name, "reference": name.replace(" ", "-")},
        )
        project_ids.append(created.json()["id"])
    document = await client.post(
        f"/api/projects/{project_ids[0]}/documents",
        headers=headers,
        json={
            "title": "Drawing",
            "file_url": "https://files.example.com/drawing.pdf",
        },
    )

    response = await client.post(
        f"/api/projects/{project_ids[1]}/rfis",
        headers=headers,
        json={
            "document_id": document.json()["id"],
            "title": "Cross-project RFI",
            "description": "This document belongs to another project.",
        },
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_invited_user_joins_project_during_registration(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    owner_token = await register(client, "main@example.com")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    project = await client.post(
        "/api/projects",
        headers=owner_headers,
        json={"name": "Partner Works", "reference": "PW-010"},
    )
    project_id = project.json()["id"]
    invitation = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=owner_headers,
        json={
            "email": "partner@example.com",
            "role": "subcontractor",
        },
    )
    assert invitation.status_code == 201
    invitation_data = invitation.json()
    assert "token" in invitation_data

    details = await client.get(
        f"/api/project-invitations/{invitation_data['token']}",
    )
    assert details.status_code == 200
    assert details.json()["project_name"] == "Partner Works"

    registration = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": "Partner Organization",
            "email": "PARTNER@example.com",
            "password": "secure-password",
            "invitation_token": invitation_data["token"],
        },
    )
    assert registration.status_code == 201
    partner_headers = {
        "Authorization": f"Bearer {registration.json()['access_token']}",
    }
    projects = await client.get("/api/projects", headers=partner_headers)
    assert len(projects.json()) == 1
    assert projects.json()[0]["role"] == "subcontractor"

    async with session_factory() as session:
        event_types = set(await session.scalars(select(OutboxEvent.event_type)))
    assert "project.invitation.accepted" in event_types


@pytest.mark.asyncio
async def test_project_invitations_require_main_contractor_and_limit_role(
    client: AsyncClient,
) -> None:
    owner_token = await register(client, "main-role@example.com")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    project = await client.post(
        "/api/projects",
        headers=owner_headers,
        json={"name": "Secure Works", "reference": "SW-010"},
    )
    project_id = project.json()["id"]
    outsider_token = await register(client, "outsider-role@example.com")
    outsider_headers = {"Authorization": f"Bearer {outsider_token}"}

    forbidden = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=outsider_headers,
        json={"email": "person@example.com", "role": "client"},
    )
    assert forbidden.status_code == 404
    invalid_role = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=owner_headers,
        json={"email": "person@example.com", "role": "main_contractor"},
    )
    assert invalid_role.status_code == 422


@pytest.mark.asyncio
async def test_document_revisions_are_preserved_and_archiving_is_reversible_safe(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    token = await register(client, "revision@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project = await client.post(
        "/api/projects",
        headers=headers,
        json={"name": "Revision Works", "reference": "RW-001"},
    )
    project_id = project.json()["id"]
    created = await client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        json={
            "title": "Drawing Rev 1",
            "file_url": "https://files.example.com/drawing-r1.pdf",
        },
    )
    assert created.status_code == 201
    document = created.json()
    assert document["revision_history"][0]["revision"] == 1

    new_revision = await client.post(
        f"/api/projects/{project_id}/documents/{document['id']}/revisions",
        headers=headers,
        json={
            "title": "Drawing Rev 2",
            "file_url": "https://files.example.com/drawing-r2.pdf",
        },
    )
    assert new_revision.status_code == 201
    details = await client.get(
        f"/api/projects/{project_id}",
        headers=headers,
    )
    latest = details.json()["documents"][0]
    assert latest["revision"] == 2
    assert latest["title"] == "Drawing Rev 2"
    assert [item["title"] for item in latest["revision_history"]] == [
        "Drawing Rev 1",
        "Drawing Rev 2",
    ]

    archived = await client.delete(
        f"/api/projects/{project_id}/documents/{document['id']}",
        headers=headers,
    )
    assert archived.status_code == 204
    blocked_revision = await client.post(
        f"/api/projects/{project_id}/documents/{document['id']}/revisions",
        headers=headers,
        json={
            "title": "Drawing Rev 3",
            "file_url": "https://files.example.com/drawing-r3.pdf",
        },
    )
    assert blocked_revision.status_code == 409

    async with session_factory() as session:
        events = set(await session.scalars(select(OutboxEvent.event_type)))
    assert "document.revision.created" in events
    assert "document.archived" in events


@pytest.mark.asyncio
async def test_rfi_response_and_close_lifecycle_requires_main_contractor(
    client: AsyncClient,
) -> None:
    main_token = await register(client, "rfi-main@example.com")
    main_headers = {"Authorization": f"Bearer {main_token}"}
    project = await client.post(
        "/api/projects",
        headers=main_headers,
        json={"name": "RFI Lifecycle", "reference": "RFI-001"},
    )
    project_id = project.json()["id"]
    document = await client.post(
        f"/api/projects/{project_id}/documents",
        headers=main_headers,
        json={
            "title": "Specification",
            "file_url": "https://files.example.com/spec.pdf",
        },
    )
    rfi = await client.post(
        f"/api/projects/{project_id}/rfis",
        headers=main_headers,
        json={
            "document_id": document.json()["id"],
            "title": "Confirm material",
            "description": "Confirm the proposed material.",
        },
    )
    rfi_id = rfi.json()["id"]

    rejected_close = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi_id}",
        headers=main_headers,
        json={"status": "closed"},
    )
    assert rejected_close.status_code == 409
    response = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi_id}",
        headers=main_headers,
        json={"response": "Use the material specified in section 4."},
    )
    assert response.status_code == 200
    assert response.json()["response"] == "Use the material specified in section 4."
    assert response.json()["responded_by_user_id"] is not None

    closed = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi_id}",
        headers=main_headers,
        json={"status": "closed"},
    )
    assert closed.status_code == 200
    assert closed.json()["closed_at"] is not None
    reopened = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi_id}",
        headers=main_headers,
        json={"status": "open"},
    )
    assert reopened.status_code == 200
    assert reopened.json()["closed_at"] is None


@pytest.mark.asyncio
async def test_rfi_can_be_assigned_to_project_member_but_not_an_outsider(
    client: AsyncClient,
) -> None:
    main_token = await register(client, "assignment-main@example.com")
    main_headers = {"Authorization": f"Bearer {main_token}"}
    project = await client.post(
        "/api/projects",
        headers=main_headers,
        json={"name": "RFI Assignment", "reference": "RFI-A01"},
    )
    project_id = project.json()["id"]
    invitation = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=main_headers,
        json={"email": "consultant@example.com", "role": "consultant"},
    )
    consultant = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": "Consultant Organization",
            "email": "consultant@example.com",
            "password": "secure-password",
            "invitation_token": invitation.json()["token"],
        },
    )
    consultant_headers = {
        "Authorization": f"Bearer {consultant.json()['access_token']}",
    }
    document = await client.post(
        f"/api/projects/{project_id}/documents",
        headers=main_headers,
        json={
            "title": "Assignment Drawing",
            "file_url": "https://files.example.com/assignment.pdf",
        },
    )
    rfi = await client.post(
        f"/api/projects/{project_id}/rfis",
        headers=main_headers,
        json={
            "document_id": document.json()["id"],
            "title": "Check clearance",
            "description": "Confirm the minimum clearance.",
        },
    )

    assigned = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi.json()['id']}",
        headers=main_headers,
        json={"assigned_to_user_id": consultant.json()["user"]["id"]},
    )
    assert assigned.status_code == 200
    assert assigned.json()["assigned_to_user_id"] == consultant.json()["user"]["id"]

    outsider_token = await register(client, "not-a-member@example.com")
    outsider_me = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {outsider_token}"},
    )
    invalid_assignee = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi.json()['id']}",
        headers=main_headers,
        json={"assigned_to_user_id": outsider_me.json()["id"]},
    )
    assert invalid_assignee.status_code == 422

    forbidden_close = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi.json()['id']}",
        headers=consultant_headers,
        json={"status": "closed"},
    )
    assert forbidden_close.status_code == 403
    response = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi.json()['id']}",
        headers=consultant_headers,
        json={"response": "Clearance is confirmed."},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_commercial_records_cannot_link_across_projects_or_skip_stages(
    client: AsyncClient,
) -> None:
    token = await register(client, "commercial-boundary@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    projects = []
    for name in ("Commercial A", "Commercial B"):
        created = await client.post(
            "/api/projects",
            headers=headers,
            json={"name": name, "reference": name.replace(" ", "-")},
        )
        projects.append(created.json()["id"])
    instruction = await client.post(
        f"/api/projects/{projects[0]}/commercial-records",
        headers=headers,
        json={
            "stage": "instruction",
            "title": "Instruction",
            "description": "Issue the work instruction.",
        },
    )
    assert instruction.status_code == 201
    invalid_stage = await client.post(
        f"/api/projects/{projects[1]}/commercial-records",
        headers=headers,
        json={
            "stage": "variation",
            "predecessor_id": instruction.json()["id"],
            "title": "Variation",
            "description": "This cannot reference another project.",
            "amount": "10.00",
        },
    )
    assert invalid_stage.status_code == 404
    missing_amount = await client.post(
        f"/api/projects/{projects[0]}/commercial-records",
        headers=headers,
        json={
            "stage": "variation",
            "predecessor_id": instruction.json()["id"],
            "title": "Variation",
            "description": "Monetary records require an amount.",
        },
    )
    assert missing_amount.status_code == 422


@pytest.mark.asyncio
async def test_commercial_workflow_links_and_transitions_are_enforced(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    token = await register(client, "commercial@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project = await client.post(
        "/api/projects",
        headers=headers,
        json={"name": "Commercial Chain", "reference": "CC-001"},
    )
    project_id = project.json()["id"]

    instruction = await client.post(
        f"/api/projects/{project_id}/commercial-records",
        headers=headers,
        json={
            "stage": "instruction",
            "title": "Proceed with extra works",
            "description": "Issue the site instruction for the additional works.",
        },
    )
    assert instruction.status_code == 201
    issued_instruction = await client.patch(
        f"/api/projects/{project_id}/commercial-records/{instruction.json()['id']}",
        headers=headers,
        json={"status": "issued"},
    )
    assert issued_instruction.status_code == 200

    variation = await client.post(
        f"/api/projects/{project_id}/commercial-records",
        headers=headers,
        json={
            "stage": "variation",
            "predecessor_id": instruction.json()["id"],
            "title": "Variation 001",
            "description": "Price the additional work.",
            "amount": "12500.00",
        },
    )
    assert variation.status_code == 201
    assert (
        await client.patch(
            f"/api/projects/{project_id}/commercial-records/{variation.json()['id']}",
            headers=headers,
            json={"status": "submitted"},
        )
    ).status_code == 200
    approved_variation = await client.patch(
        f"/api/projects/{project_id}/commercial-records/{variation.json()['id']}",
        headers=headers,
        json={"status": "approved"},
    )
    assert approved_variation.status_code == 200

    application = await client.post(
        f"/api/projects/{project_id}/commercial-records",
        headers=headers,
        json={
            "stage": "payment_application",
            "predecessor_id": variation.json()["id"],
            "title": "Application 001",
            "description": "Application for the approved variation.",
            "amount": "12500.00",
            "currency": "ZAR",
            "due_date": "2027-01-31",
        },
    )
    assert application.status_code == 201
    assert (
        await client.patch(
            f"/api/projects/{project_id}/commercial-records/{application.json()['id']}",
            headers=headers,
            json={"status": "submitted"},
        )
    ).status_code == 200
    approved_application = await client.patch(
        f"/api/projects/{project_id}/commercial-records/{application.json()['id']}",
        headers=headers,
        json={"status": "approved"},
    )
    assert approved_application.status_code == 200

    certificate = await client.post(
        f"/api/projects/{project_id}/commercial-records",
        headers=headers,
        json={
            "stage": "certificate",
            "predecessor_id": application.json()["id"],
            "title": "Certificate 001",
            "description": "Certified amount.",
            "amount": "12000.00",
        },
    )
    assert certificate.status_code == 201
    assert (
        await client.patch(
            f"/api/projects/{project_id}/commercial-records/{certificate.json()['id']}",
            headers=headers,
            json={"status": "issued"},
        )
    ).status_code == 200

    payment = await client.post(
        f"/api/projects/{project_id}/commercial-records",
        headers=headers,
        json={
            "stage": "payment",
            "predecessor_id": certificate.json()["id"],
            "title": "Payment 001",
            "description": "Payment received against certificate 001.",
            "amount": "12000.00",
        },
    )
    assert payment.status_code == 201
    missing_payment_reference = await client.patch(
        f"/api/projects/{project_id}/commercial-records/{payment.json()['id']}",
        headers=headers,
        json={"status": "paid"},
    )
    assert missing_payment_reference.status_code == 422
    paid = await client.patch(
        f"/api/projects/{project_id}/commercial-records/{payment.json()['id']}",
        headers=headers,
        json={
            "status": "paid",
            "payment_reference": "BANK-REF-2027-001",
        },
    )
    assert paid.status_code == 200
    assert paid.json()["payment_reference"] == "BANK-REF-2027-001"
    assert paid.json()["paid_at"] is not None

    detail = await client.get(f"/api/projects/{project_id}", headers=headers)
    assert len(detail.json()["commercial_records"]) == 5
    async with session_factory() as session:
        event_types = set(await session.scalars(select(OutboxEvent.event_type)))
    assert "commercial.instruction.created" in event_types
    assert "commercial.payment.status_changed" in event_types


@pytest.mark.asyncio
async def test_developer_can_create_project_as_client_update_baseline_and_invite_main_contractor(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    dev_token = await register(client, "developer@example.com")
    dev_headers = {"Authorization": f"Bearer {dev_token}"}
    project = await client.post(
        "/api/projects",
        headers=dev_headers,
        json={
            "name": "Developer Mall",
            "reference": "DM-001",
            "creator_role": "client",
            "original_contract_sum": "5000000.00",
            "retention_percentage": "5.00",
            "currency": "ZAR",
        },
    )
    assert project.status_code == 201
    data = project.json()
    assert data["role"] == "client"
    assert data["original_contract_sum"] == "5000000.00"
    assert data["retention_percentage"] == "5.00"

    project_id = data["id"]
    mc_invite = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=dev_headers,
        json={"email": "mc@example.com", "role": "main_contractor"},
    )
    assert mc_invite.status_code == 201

    mc_reg = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": "MC Builders",
            "email": "mc@example.com",
            "password": "secure-password",
            "invitation_token": mc_invite.json()["token"],
        },
    )
    assert mc_reg.status_code == 201
    mc_headers = {"Authorization": f"Bearer {mc_reg.json()['access_token']}"}

    duplicate_mc = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=dev_headers,
        json={"email": "mc2@example.com", "role": "main_contractor"},
    )
    assert duplicate_mc.status_code == 422

    updated = await client.patch(
        f"/api/projects/{project_id}",
        headers=mc_headers,
        json={
            "original_contract_sum": "5500000.00",
            "retention_percentage": "7.50",
            "status": "active",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["original_contract_sum"] == "5500000.00"
    assert updated.json()["retention_percentage"] == "7.50"

    sub_invite = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=mc_headers,
        json={"email": "sub-role@example.com", "role": "subcontractor"},
    )
    sub_reg = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": "Sub Org",
            "email": "sub-role@example.com",
            "password": "secure-password",
            "invitation_token": sub_invite.json()["token"],
        },
    )
    forbidden_patch = await client.patch(
        f"/api/projects/{project_id}",
        headers={"Authorization": f"Bearer {sub_reg.json()['access_token']}"},
        json={"original_contract_sum": "1.00"},
    )
    assert forbidden_patch.status_code == 403

    async with session_factory() as session:
        event_types = set(await session.scalars(select(OutboxEvent.event_type)))
    assert "project.updated" in event_types


@pytest.mark.asyncio
async def test_principal_agent_can_close_and_reopen_rfi(client: AsyncClient) -> None:
    main_token = await register(client, "pa-rfi-main@example.com")
    main_headers = {"Authorization": f"Bearer {main_token}"}
    project = await client.post(
        "/api/projects",
        headers=main_headers,
        json={"name": "PA RFI Works", "reference": "PRW-001"},
    )
    project_id = project.json()["id"]
    pa_invite = await client.post(
        f"/api/projects/{project_id}/invitations",
        headers=main_headers,
        json={"email": "pa@example.com", "role": "principal_agent"},
    )
    pa_reg = await client.post(
        "/api/auth/register",
        json={
            "tenant_name": "PA Studio",
            "email": "pa@example.com",
            "password": "secure-password",
            "invitation_token": pa_invite.json()["token"],
        },
    )
    pa_headers = {"Authorization": f"Bearer {pa_reg.json()['access_token']}"}
    document = await client.post(
        f"/api/projects/{project_id}/documents",
        headers=main_headers,
        json={
            "title": "Arch Plan",
            "file_url": "https://files.example.com/arch.pdf",
        },
    )
    rfi = await client.post(
        f"/api/projects/{project_id}/rfis",
        headers=main_headers,
        json={
            "document_id": document.json()["id"],
            "title": "Door schedule",
            "description": "Confirm fire rating.",
        },
    )
    rfi_id = rfi.json()["id"]

    responded = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi_id}",
        headers=pa_headers,
        json={"response": "60-minute FD60 rating."},
    )
    assert responded.status_code == 200
    closed = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi_id}",
        headers=pa_headers,
        json={"status": "closed"},
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "closed"
    reopened = await client.patch(
        f"/api/projects/{project_id}/rfis/{rfi_id}",
        headers=pa_headers,
        json={"status": "open"},
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "open"
