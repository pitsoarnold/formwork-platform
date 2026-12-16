"""Seed the local database with the Maseru Mall Phase 2 demo project.

Run after applying migrations with ``python -m scripts.seed_data``.
"""

import asyncio
from collections.abc import Mapping
from datetime import date, datetime, UTC
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.database import AsyncSessionLocal, engine
from app.core.security import get_password_hash, verify_password
from app.models.document import Document
from app.models.document_revision import DocumentRevision
from app.models.enums import (
    DocumentStatus,
    InstructionStatus,
    OrganizationRole,
    PaymentApplicationStatus,
    PaymentCertificateStatus,
    ProjectRole,
    ProjectStatus,
    RFIStatus,
    VariationStatus,
)
from app.models.instruction import Instruction
from app.models.notification import Notification
from app.models.outbox_event import OutboxEvent
from app.models.payment_application import PaymentApplication
from app.models.payment_certificate import PaymentCertificate
from app.models.project import Project
from app.models.project_membership import ProjectMembership
from app.models.rfi import RFI
from app.models.tenant import Tenant
from app.models.user import User
from app.models.variation import Variation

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
        "project_role": ProjectRole.QUANTITY_SURVEYOR,
    },
    {
        "email": "architect@pioneer.co.ls",
        "tenant_name": TENANT_NAMES[3],
        "organization_role": OrganizationRole.ORG_MEMBER,
        "project_role": ProjectRole.PRINCIPAL_AGENT,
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
    *,
    actor: User | None = None,
    actor_role: ProjectRole | None = None,
) -> OutboxEvent:
    return OutboxEvent(
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=payload,
        actor_user_id=actor.id if actor else None,
        actor_role=actor_role.value if actor_role else None,
        tenant_id=actor.tenant_id if actor else None,
        occurred_at=datetime.now(UTC),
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
                    original_contract_sum=Decimal("18500000.00"),
                    retention_percentage=Decimal("5.00"),
                    currency="ZAR",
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
                {
                    "name": PROJECT_NAME,
                    "status": ProjectStatus.ACTIVE,
                    "original_contract_sum": Decimal("18500000.00"),
                    "retention_percentage": Decimal("5.00"),
                    "currency": "ZAR",
                },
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
                        originating_tenant_id=originator.tenant_id,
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
                        "originating_tenant_id": originator.tenant_id,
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

            rfis: dict[str, RFI] = {}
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
                rfis[rfi_seed["title"]] = rfi

            foundation_rfi = rfis[RFI_SEEDS[0]["title"]]
            roof_rfi = rfis[RFI_SEEDS[1]["title"]]
            instruction = await session.scalar(
                select(Instruction)
                .where(
                    Instruction.project_id == project.id,
                    Instruction.reference_number == "SI-001",
                )
                .limit(1),
            )
            instruction_values = {
                "title": "Foundation depth change at Gridline B4",
                "details": (
                    "Proceed with the revised 2.5m trench depth, subject to "
                    "confirmation of the rock level and the approved variation."
                ),
                "issued_by_user_id": users["agent@thababosiu.co.ls"].id,
                "issued_by_role": ProjectRole.MAIN_CONTRACTOR,
                "status": InstructionStatus.ISSUED,
                "linked_rfi_id": foundation_rfi.id,
                "supporting_document_id": documents[
                    "Geotechnical Soil Report - Phase 2"
                ].id,
            }
            if instruction is None:
                instruction = Instruction(
                    project_id=project.id,
                    reference_number="SI-001",
                    **instruction_values,
                )
                session.add(instruction)
                await session.flush()
                events.append(
                    _event(
                        "instruction",
                        instruction.id,
                        "instruction.issued",
                        {
                            "project_id": str(project.id),
                            "reference_number": instruction.reference_number,
                            "status_before": None,
                            "status_after": instruction.status.value,
                        },
                        actor=users["agent@thababosiu.co.ls"],
                        actor_role=ProjectRole.MAIN_CONTRACTOR,
                    ),
                )
            else:
                _set_fields(instruction, instruction_values)

            application = await session.scalar(
                select(PaymentApplication)
                .where(
                    PaymentApplication.project_id == project.id,
                    PaymentApplication.application_number == "PA-001",
                )
                .limit(1),
            )
            application_values = {
                "period_start": date(2026, 12, 1),
                "period_end": date(2026, 12, 31),
                "submitted_by_user_id": users["agent@thababosiu.co.ls"].id,
                "claimed_amount": Decimal("3500000.00"),
                "status": PaymentApplicationStatus.CERTIFIED,
                "notes": "December 2026 valuation, including certified work to date.",
            }
            if application is None:
                application = PaymentApplication(
                    project_id=project.id,
                    application_number="PA-001",
                    **application_values,
                )
                session.add(application)
                await session.flush()
                events.append(
                    _event(
                        "payment_application",
                        application.id,
                        "payment_application.certified",
                        {
                            "project_id": str(project.id),
                            "application_number": application.application_number,
                            "status_before": PaymentApplicationStatus.UNDER_REVIEW.value,
                            "status_after": application.status.value,
                            "claimed_amount": str(application.claimed_amount),
                        },
                        actor=users["qs@mokoena.co.ls"],
                        actor_role=ProjectRole.QUANTITY_SURVEYOR,
                    ),
                )
            else:
                _set_fields(application, application_values)

            certificate = await session.scalar(
                select(PaymentCertificate)
                .where(
                    PaymentCertificate.project_id == project.id,
                    PaymentCertificate.certificate_number == "PC-001",
                )
                .limit(1),
            )
            certificate_values = {
                "payment_application_id": application.id,
                "certified_amount": Decimal("3200000.00"),
                "retention_amount": Decimal("160000.00"),
                "certified_by_user_id": users["qs@mokoena.co.ls"].id,
                "status": PaymentCertificateStatus.ISSUED,
                "payment_status_reference": None,
            }
            if certificate is None:
                certificate = PaymentCertificate(
                    project_id=project.id,
                    certificate_number="PC-001",
                    **certificate_values,
                )
                session.add(certificate)
                await session.flush()
                events.append(
                    _event(
                        "payment_certificate",
                        certificate.id,
                        "payment_certificate.issued",
                        {
                            "project_id": str(project.id),
                            "certificate_number": certificate.certificate_number,
                            "status_before": None,
                            "status_after": certificate.status.value,
                            "certified_amount": str(certificate.certified_amount),
                            "retention_amount": str(certificate.retention_amount),
                        },
                        actor=users["qs@mokoena.co.ls"],
                        actor_role=ProjectRole.QUANTITY_SURVEYOR,
                    ),
                )
            else:
                _set_fields(certificate, certificate_values)

            variation_seeds = (
                {
                    "variation_number": "VO-001",
                    "title": "Additional excavation to revised foundation depth",
                    "description": (
                        "Additional excavation and cart-away arising from the "
                        "foundation depth clarification."
                    ),
                    "source_instruction_id": instruction.id,
                    "source_rfi_id": foundation_rfi.id,
                    "proposed_by_user_id": users["foreman@maseruelectrical.co.ls"].id,
                    "submitted_by_user_id": users["foreman@maseruelectrical.co.ls"].id,
                    "submitted_at": datetime(2026, 12, 10, tzinfo=UTC),
                    "status": VariationStatus.SUBMITTED,
                    "claimed_amount": Decimal("185000.00"),
                    "assessed_amount": None,
                    "certified_amount": None,
                    "qs_assessed_by_user_id": None,
                    "qs_assessed_at": None,
                    "approved_by_user_id": None,
                    "approved_at": None,
                    "rejection_reason": None,
                    "supporting_document_id": documents[
                        "Geotechnical Soil Report - Phase 2"
                    ].id,
                    "payment_certificate_id": None,
                },
                {
                    "variation_number": "VO-002",
                    "title": "Local roof truss supplier substitution",
                    "description": (
                        "Substitution to an approved Lesotho supplier to protect "
                        "the programme from supply-chain delays."
                    ),
                    "source_instruction_id": None,
                    "source_rfi_id": roof_rfi.id,
                    "proposed_by_user_id": users["agent@thababosiu.co.ls"].id,
                    "submitted_by_user_id": users["agent@thababosiu.co.ls"].id,
                    "submitted_at": datetime(2026, 11, 20, tzinfo=UTC),
                    "status": VariationStatus.CERTIFIED,
                    "claimed_amount": Decimal("250000.00"),
                    "assessed_amount": Decimal("220000.00"),
                    "certified_amount": Decimal("220000.00"),
                    "qs_assessed_by_user_id": users["qs@mokoena.co.ls"].id,
                    "qs_assessed_at": datetime(2026, 11, 25, tzinfo=UTC),
                    "approved_by_user_id": users["agent@thababosiu.co.ls"].id,
                    "approved_at": datetime(2026, 11, 28, tzinfo=UTC),
                    "rejection_reason": None,
                    "supporting_document_id": documents[
                        "JBCC Principal Building Agreement (Signed)"
                    ].id,
                    "payment_certificate_id": certificate.id,
                },
            )
            for variation_seed in variation_seeds:
                variation = await session.scalar(
                    select(Variation)
                    .where(
                        Variation.project_id == project.id,
                        Variation.variation_number
                        == variation_seed["variation_number"],
                    )
                    .limit(1),
                )
                if variation is None:
                    variation = Variation(
                        project_id=project.id,
                        **variation_seed,
                    )
                    session.add(variation)
                    await session.flush()
                    variation_status = variation.status
                    if variation_status is VariationStatus.SUBMITTED:
                        actor = users["foreman@maseruelectrical.co.ls"]
                        event_type = "variation.submitted"
                        actor_role = ProjectRole.SUBCONTRACTOR
                    else:
                        actor = users["qs@mokoena.co.ls"]
                        event_type = "variation.certified"
                        actor_role = ProjectRole.QUANTITY_SURVEYOR
                    events.append(
                        _event(
                            "variation",
                            variation.id,
                            event_type,
                            {
                                "project_id": str(project.id),
                                "variation_number": variation.variation_number,
                                "status_before": None,
                                "status_after": variation.status.value,
                                "claimed_amount": str(variation.claimed_amount),
                                "assessed_amount": (
                                    str(variation.assessed_amount)
                                    if variation.assessed_amount is not None
                                    else None
                                ),
                                "certified_amount": (
                                    str(variation.certified_amount)
                                    if variation.certified_amount is not None
                                    else None
                                ),
                            },
                            actor=actor,
                            actor_role=actor_role,
                        ),
                    )
                else:
                    _set_fields(variation, variation_seed)

            notification_seeds = (
                (
                    users["qs@mokoena.co.ls"],
                    "Variation VO-001 awaits assessment",
                    "Additional excavation to revised foundation depth",
                    f"/projects/{project.id}?tab=variations",
                ),
                (
                    users["foreman@maseruelectrical.co.ls"],
                    "Instruction SI-001 issued",
                    instruction.title,
                    f"/projects/{project.id}?tab=instructions",
                ),
                (
                    users["agent@thababosiu.co.ls"],
                    "Payment Certificate PC-001 issued",
                    "Certified amount: ZAR 3,200,000.00; retention: ZAR 160,000.00.",
                    f"/projects/{project.id}?tab=payments",
                ),
            )
            for recipient, notification_title, message, action_url in notification_seeds:
                exists = await session.scalar(
                    select(Notification.id)
                    .where(
                        Notification.user_id == recipient.id,
                        Notification.project_id == project.id,
                        Notification.title == notification_title,
                    )
                    .limit(1),
                )
                if exists is None:
                    session.add(
                        Notification(
                            user_id=recipient.id,
                            tenant_id=recipient.tenant_id,
                            project_id=project.id,
                            title=notification_title,
                            message=message,
                            action_url=action_url,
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
