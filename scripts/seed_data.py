"""Seed the local database with the Maseru Mall Phase 2 demo project.

Run after applying migrations with ``python -m scripts.seed_data``.
"""

import asyncio
from collections.abc import Mapping
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.database import AsyncSessionLocal, engine
from app.core.security import get_password_hash, verify_password
from app.models.document import Document
from app.models.document_revision import DocumentRevision
from app.models.enums import (
    DocumentStatus,
    OrganizationRole,
    ProjectRole,
    ProjectStatus,
    RFIStatus,
)
from app.models.outbox_event import OutboxEvent
from app.models.project import Project
from app.models.project_membership import ProjectMembership
from app.models.rfi import RFI
from app.models.tenant import Tenant
from app.models.user import User

DEMO_PASSWORD = "password123"
PROJECT_NAME = "Maseru Mall Phase 2"
PROJECT_REFERENCE = "MM-P2"

TENANT_NAMES = (
    "Thaba Bosiu Civils",
    "Maseru Electrical Services",
    "Mokoena & Associates Quantity Surveyors",
    "Pioneer Architects",
)

USER_SEEDS = (
    {
        "email": "admin@thababosiu.co.ls",
        "tenant_name": TENANT_NAMES[0],
        "organization_role": OrganizationRole.ORG_ADMIN,
        "project_role": ProjectRole.MAIN_CONTRACTOR,
    },
    {
        "email": "agent@thababosiu.co.ls",
        "tenant_name": TENANT_NAMES[0],
        "organization_role": OrganizationRole.ORG_MEMBER,
        "project_role": ProjectRole.MAIN_CONTRACTOR,
    },
    {
        "email": "foreman@maseruelectrical.co.ls",
        "tenant_name": TENANT_NAMES[1],
        "organization_role": OrganizationRole.ORG_MEMBER,
        "project_role": ProjectRole.SUBCONTRACTOR,
    },
    {
        "email": "qs@mokoena.co.ls",
        "tenant_name": TENANT_NAMES[2],
        "organization_role": OrganizationRole.ORG_MEMBER,
        "project_role": ProjectRole.CONSULTANT,
    },
    {
        "email": "architect@pioneer.co.ls",
        "tenant_name": TENANT_NAMES[3],
        "organization_role": OrganizationRole.ORG_MEMBER,
        "project_role": ProjectRole.CONSULTANT,
    },
)

DOCUMENT_SEEDS = (
    {
        "title": "JBCC Principal Building Agreement (Signed)",
        "revision": 1,
        "filename": "jbcc-principal-building-agreement",
        "originator_email": "agent@thababosiu.co.ls",
    },
    {
        "title": "Approved Bill of Quantities (BoQ) - QS Certified",
        "revision": 2,
        "filename": "approved-bill-of-quantities",
        "originator_email": "qs@mokoena.co.ls",
    },
    {
        "title": "Geotechnical Soil Report - Phase 2",
        "revision": 1,
        "filename": "geotechnical-soil-report-phase-2",
        "originator_email": "architect@pioneer.co.ls",
    },
)

RFI_SEEDS = (
    {
        "title": "Clarification on foundation depth at Gridline B4",
        "document_title": "Geotechnical Soil Report - Phase 2",
        "description": (
            "The Geotech report indicates rock at 1.5m, but the structural "
            "drawings show a 2.5m trench. Please advise on the variation required."
        ),
    },
    {
        "title": "Approval for alternate roof truss supplier",
        "document_title": "JBCC Principal Building Agreement (Signed)",
        "description": (
            "Due to supply chain delays, we propose using a local Lesotho "
            "supplier for the timber roof trusses. Requesting Principal Agent "
            "approval for this substitution."
        ),
    },
)


def _set_fields(record: Any, values: Mapping[str, Any]) -> bool:
    changed = False
    for field, value in values.items():
        if getattr(record, field) != value:
            setattr(record, field, value)
            changed = True
    return changed


def _event(
    aggregate_type: str,
    aggregate_id: Any,
    event_type: str,
    payload: dict[str, Any],
) -> OutboxEvent:
    return OutboxEvent(
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=payload,
    )


async def seed_data(
    session_factory: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
) -> None:
    events: list[OutboxEvent] = []

    async with session_factory() as session:
        async with session.begin():
            tenants: dict[str, Tenant] = {}
            for tenant_name in TENANT_NAMES:
                tenant = await session.scalar(
                    select(Tenant).where(Tenant.name == tenant_name).limit(1),
                )
                if tenant is None:
                    tenant = Tenant(name=tenant_name)
                    session.add(tenant)
                    await session.flush()
                    events.append(
                        _event(
                            "tenant",
                            tenant.id,
                            "tenant.created",
                            {"tenant_id": str(tenant.id), "name": tenant.name},
                        ),
                    )
                tenants[tenant_name] = tenant

            users: dict[str, User] = {}
            for user_seed in USER_SEEDS:
                email = user_seed["email"]
                tenant = tenants[user_seed["tenant_name"]]
                user = await session.scalar(
                    select(User)
                    .where(func.lower(User.email) == email)
                    .limit(1),
                )
                if user is None:
                    user = User(
                        tenant_id=tenant.id,
                        email=email,
                        password_hash=get_password_hash(DEMO_PASSWORD),
                        is_active=True,
                        role=user_seed["organization_role"],
                    )
                    session.add(user)
                    await session.flush()
                    events.append(
                        _event(
                            "user",
                            user.id,
                            "user.registered",
                            {
                                "user_id": str(user.id),
                                "tenant_id": str(tenant.id),
                                "email": user.email,
                            },
                        ),
                    )
                else:
                    if user.tenant_id != tenant.id:
                        raise ValueError(
                            f"{email} already belongs to another organization; "
                            "refusing to move the existing account.",
                        )
                    try:
                        password_matches = verify_password(
                            DEMO_PASSWORD,
                            user.password_hash,
                        )
                    except (TypeError, ValueError):
                        password_matches = False

                    changes = {
                        "email": email,
                        "is_active": True,
                        "role": user_seed["organization_role"],
                    }
                    changed = _set_fields(user, changes)
                    if not password_matches:
                        user.password_hash = get_password_hash(DEMO_PASSWORD)
                        changed = True
                    if changed:
                        events.append(
                            _event(
                                "user",
                                user.id,
                                "user.updated",
                                {
                                    "user_id": str(user.id),
                                    "tenant_id": str(tenant.id),
                                    "email": user.email,
                                },
                            ),
                        )
                users[email] = user

            project = await session.scalar(
                select(Project)
                .where(Project.reference == PROJECT_REFERENCE)
                .limit(1),
            )
            if project is None:
                project = Project(
                    name=PROJECT_NAME,
                    reference=PROJECT_REFERENCE,
                    status=ProjectStatus.ACTIVE,
                )
                session.add(project)
                await session.flush()
                events.append(
                    _event(
                        "project",
                        project.id,
                        "project.created",
                        {
                            "project_id": str(project.id),
                            "name": project.name,
                            "reference": project.reference,
                        },
                    ),
                )
            elif _set_fields(
                project,
                {"name": PROJECT_NAME, "status": ProjectStatus.ACTIVE},
            ):
                events.append(
                    _event(
                        "project",
                        project.id,
                        "project.updated",
                        {
                            "project_id": str(project.id),
                            "name": project.name,
                            "reference": project.reference,
                        },
                    ),
                )

            for user_seed in USER_SEEDS:
                user = users[user_seed["email"]]
                membership = await session.scalar(
                    select(ProjectMembership)
                    .where(
                        ProjectMembership.project_id == project.id,
                        ProjectMembership.user_id == user.id,
                    )
                    .limit(1),
                )
                if membership is None:
                    membership = ProjectMembership(
                        project_id=project.id,
                        tenant_id=user.tenant_id,
                        user_id=user.id,
                        role=user_seed["project_role"],
                    )
                    session.add(membership)
                    await session.flush()
                    events.append(
                        _event(
                            "project_membership",
                            membership.id,
                            "project.membership.created",
                            {
                                "project_id": str(project.id),
                                "user_id": str(user.id),
                                "role": user_seed["project_role"].value,
                            },
                        ),
                    )
                elif _set_fields(
                    membership,
                    {
                        "tenant_id": user.tenant_id,
                        "role": user_seed["project_role"],
                    },
                ):
                    events.append(
                        _event(
                            "project_membership",
                            membership.id,
                            "project.membership.updated",
                            {
                                "project_id": str(project.id),
                                "user_id": str(user.id),
                                "role": user_seed["project_role"].value,
                            },
                        ),
                    )

            documents: dict[str, Document] = {}
            for document_seed in DOCUMENT_SEEDS:
                title = document_seed["title"]
                revision_count = document_seed["revision"]
                originator = users[document_seed["originator_email"]]
                document = await session.scalar(
                    select(Document)
                    .where(
                        Document.project_id == project.id,
                        Document.title == title,
                    )
                    .limit(1),
                )
                current_url = (
                    "https://example.com/maseru-mall-phase-2/"
                    f"{document_seed['filename']}-rev-{revision_count}.pdf"
                )
                if document is None:
                    document = Document(
                        project_id=project.id,
                        title=title,
                        file_url=current_url,
                        revision=revision_count,
                        status=DocumentStatus.CURRENT,
                    )
                    session.add(document)
                    await session.flush()
                    events.append(
                        _event(
                            "document",
                            document.id,
                            "document.created",
                            {
                                "project_id": str(project.id),
                                "document_id": str(document.id),
                                "title": title,
                                "revision": revision_count,
                            },
                        ),
                    )
                elif _set_fields(
                    document,
                    {
                        "file_url": current_url,
                        "revision": revision_count,
                        "status": DocumentStatus.CURRENT,
                    },
                ):
                    events.append(
                        _event(
                            "document",
                            document.id,
                            "document.updated",
                            {
                                "project_id": str(project.id),
                                "document_id": str(document.id),
                                "title": title,
                                "revision": revision_count,
                            },
                        ),
                    )
                documents[title] = document

                for revision_number in range(1, revision_count + 1):
                    revision_url = (
                        "https://example.com/maseru-mall-phase-2/"
                        f"{document_seed['filename']}-rev-{revision_number}.pdf"
                    )
                    revision = await session.scalar(
                        select(DocumentRevision)
                        .where(
                            DocumentRevision.document_id == document.id,
                            DocumentRevision.revision == revision_number,
                        )
                        .limit(1),
                    )
                    if revision is None:
                        revision = DocumentRevision(
                            document_id=document.id,
                            revision=revision_number,
                            title=title,
                            file_url=revision_url,
                            created_by_user_id=originator.id,
                        )
                        session.add(revision)
                        await session.flush()
                        events.append(
                            _event(
                                "document_revision",
                                revision.id,
                                "document.revision.created",
                                {
                                    "document_id": str(document.id),
                                    "revision": revision_number,
                                },
                            ),
                        )
                    elif _set_fields(
                        revision,
                        {
                            "title": title,
                            "file_url": revision_url,
                            "created_by_user_id": originator.id,
                        },
                    ):
                        events.append(
                            _event(
                                "document_revision",
                                revision.id,
                                "document.revision.updated",
                                {
                                    "document_id": str(document.id),
                                    "revision": revision_number,
                                },
                            ),
                        )

            for rfi_seed in RFI_SEEDS:
                document = documents[rfi_seed["document_title"]]
                rfi = await session.scalar(
                    select(RFI)
                    .where(
                        RFI.project_id == project.id,
                        RFI.title == rfi_seed["title"],
                    )
                    .limit(1),
                )
                values = {
                    "document_id": document.id,
                    "description": rfi_seed["description"],
                    "status": RFIStatus.OPEN,
                    "response": None,
                    "assigned_to_user_id": None,
                    "responded_by_user_id": None,
                    "responded_at": None,
                    "closed_at": None,
                }
                if rfi is None:
                    rfi = RFI(
                        project_id=project.id,
                        title=rfi_seed["title"],
                        **values,
                    )
                    session.add(rfi)
                    await session.flush()
                    events.append(
                        _event(
                            "rfi",
                            rfi.id,
                            "rfi.created",
                            {
                                "project_id": str(project.id),
                                "rfi_id": str(rfi.id),
                                "title": rfi.title,
                            },
                        ),
                    )
                elif _set_fields(rfi, values):
                    events.append(
                        _event(
                            "rfi",
                            rfi.id,
                            "rfi.updated",
                            {
                                "project_id": str(project.id),
                                "rfi_id": str(rfi.id),
                                "title": rfi.title,
                            },
                        ),
                    )

            session.add_all(events)

    print(
        f"Seeded {PROJECT_NAME} ({PROJECT_REFERENCE}) with "
        f"{len(USER_SEEDS)} users, {len(DOCUMENT_SEEDS)} documents, "
        f"and {len(RFI_SEEDS)} RFIs.",
    )


async def main() -> None:
    try:
        await seed_data()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
