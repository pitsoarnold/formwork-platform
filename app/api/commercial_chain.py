from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.api.project_access import require_project_membership
from app.models.enums import (
    InstructionStatus,
    PaymentApplicationStatus,
    PaymentCertificateStatus,
    ProjectRole,
    RFIStatus,
    VariationStatus,
)
from app.models.instruction import Instruction
from app.models.notification import Notification
from app.models.outbox_event import OutboxEvent
from app.models.payment_application import PaymentApplication
from app.models.payment_certificate import PaymentCertificate
from app.models.project import Project
from app.models.rfi import RFI
from app.models.user import User
from app.models.variation import Variation
from app.repositories.commercial import (
    get_project_member,
    list_instructions,
    list_payment_applications,
    list_payment_certificates,
    list_variations,
)
from app.schemas.commercial import (
    CommercialSummary,
    InstructionCreate,
    InstructionRead,
    InstructionUpdate,
    OutstandingVariation,
    PaymentApplicationCreate,
    PaymentApplicationRead,
    PaymentApplicationUpdate,
    PaymentCertificateCreate,
    PaymentCertificateRead,
    PaymentCertificateUpdate,
    VariationCreate,
    VariationRead,
    VariationTransition,
)
from app.schemas.notifications import NotificationRead, NotificationUpdate
from app.services.commercial_events import (
    emit_commercial_event,
    notify_project_roles,
    notify_user,
)

router = APIRouter(tags=["construction commercial chain"])

INSTRUCTION_ISSUERS = {
    ProjectRole.MAIN_CONTRACTOR,
    ProjectRole.CONSULTANT,
    ProjectRole.PRINCIPAL_AGENT,
}
VARIATION_PROPOSERS = {
    ProjectRole.MAIN_CONTRACTOR,
    ProjectRole.SUBCONTRACTOR,
}
VARIATION_REVIEWERS = {
    ProjectRole.MAIN_CONTRACTOR,
    ProjectRole.CONSULTANT,
    ProjectRole.PRINCIPAL_AGENT,
}
VARIATION_PENDING = {
    VariationStatus.PROPOSED,
    VariationStatus.SUBMITTED,
    VariationStatus.UNDER_REVIEW,
    VariationStatus.ASSESSED,
}


def _require_role(role: ProjectRole, allowed: set[ProjectRole], message: str) -> None:
    if role not in allowed:
        raise HTTPException(status_code=403, detail=message)


async def _project_entity(
    session: AsyncSession,
    model: type[Instruction] | type[Variation] | type[PaymentApplication] | type[PaymentCertificate],
    project_id: UUID,
    entity_id: UUID,
    entity_name: str,
) -> Instruction | Variation | PaymentApplication | PaymentCertificate:
    entity = await session.scalar(
        select(model).where(
            model.id == entity_id,
            model.project_id == project_id,
        ),
    )
    if entity is None:
        raise HTTPException(status_code=404, detail=f"{entity_name} not found")
    return entity


async def _project_rfi(
    session: AsyncSession,
    project_id: UUID,
    rfi_id: UUID | None,
) -> RFI | None:
    if rfi_id is None:
        return None
    rfi = await session.scalar(
        select(RFI).where(
            RFI.id == rfi_id,
            RFI.project_id == project_id,
        ),
    )
    if rfi is None:
        raise HTTPException(status_code=404, detail="RFI not found in this project")
    return rfi


async def _project_instruction(
    session: AsyncSession,
    project_id: UUID,
    instruction_id: UUID | None,
) -> Instruction | None:
    if instruction_id is None:
        return None
    instruction = await session.scalar(
        select(Instruction).where(
            Instruction.id == instruction_id,
            Instruction.project_id == project_id,
        ),
    )
    if instruction is None:
        raise HTTPException(
            status_code=404,
            detail="Instruction not found in this project",
        )
    return instruction


async def _project_document(
    session: AsyncSession,
    project_id: UUID,
    document_id: UUID | None,
) -> UUID | None:
    if document_id is None:
        return None
    from app.models.document import Document

    document = await session.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.project_id == project_id,
        ),
    )
    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found in this project",
        )
    return document.id


@router.get(
    "/api/projects/{project_id}/instructions",
    response_model=list[InstructionRead],
)
async def read_instructions(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[InstructionRead]:
    await require_project_membership(project_id, current_user, session)
    return [
        InstructionRead.model_validate(item)
        for item in await list_instructions(session, project_id)
    ]


@router.post(
    "/api/projects/{project_id}/instructions",
    response_model=InstructionRead,
    status_code=status.HTTP_201_CREATED,
)
async def issue_instruction(
    project_id: UUID,
    data: InstructionCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InstructionRead:
    membership = await require_project_membership(project_id, current_user, session)
    _require_role(
        membership.role,
        INSTRUCTION_ISSUERS,
        "Only the main contractor or consultant can issue instructions",
    )
    await _project_rfi(session, project_id, data.linked_rfi_id)
    document_id = await _project_document(
        session,
        project_id,
        data.supporting_document_id,
    )
    instruction = Instruction(
        project_id=project_id,
        reference_number=data.reference_number,
        title=data.title,
        details=data.details,
        issued_by_user_id=current_user.id,
        issued_by_role=membership.role,
        status=InstructionStatus.ISSUED,
        linked_rfi_id=data.linked_rfi_id,
        supporting_document_id=document_id,
    )
    session.add(instruction)
    await session.flush()
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="instruction",
        aggregate_id=instruction.id,
        event_type="instruction.issued",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "reference_number": instruction.reference_number,
            "status_before": None,
            "status_after": instruction.status.value,
        },
    )
    await notify_project_roles(
        session,
        project_id=project_id,
        roles={ProjectRole.SUBCONTRACTOR},
        actor_user_id=current_user.id,
        title=f"Instruction {instruction.reference_number} issued",
        message=instruction.title,
        action_url=f"/projects/{project_id}?tab=instructions",
    )
    await session.commit()
    await session.refresh(instruction)
    return InstructionRead.model_validate(instruction)


@router.patch(
    "/api/projects/{project_id}/instructions/{instruction_id}",
    response_model=InstructionRead,
)
async def update_instruction(
    project_id: UUID,
    instruction_id: UUID,
    data: InstructionUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InstructionRead:
    membership = await require_project_membership(project_id, current_user, session)
    instruction = await _project_entity(
        session,
        Instruction,
        project_id,
        instruction_id,
        "Instruction",
    )
    before = instruction.status
    if before is data.status:
        raise HTTPException(status_code=409, detail="Instruction is already in this state")
    if data.status is InstructionStatus.ACKNOWLEDGED:
        _require_role(
            membership.role,
            {ProjectRole.MAIN_CONTRACTOR, ProjectRole.SUBCONTRACTOR},
            "Only a main contractor or subcontractor can acknowledge an instruction",
        )
        if instruction.issued_by_user_id == current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Issuers cannot acknowledge their own instruction",
            )
        if before is not InstructionStatus.ISSUED:
            raise HTTPException(
                status_code=409,
                detail="Only an issued instruction can be acknowledged",
            )
        instruction.acknowledged_by_user_id = current_user.id
        instruction.acknowledged_at = datetime.now(UTC)
    elif data.status is InstructionStatus.CLOSED:
        _require_role(
            membership.role,
            INSTRUCTION_ISSUERS,
            "Only the main contractor or consultant can close an instruction",
        )
        if before is not InstructionStatus.ACKNOWLEDGED:
            raise HTTPException(
                status_code=409,
                detail="An instruction must be acknowledged before it is closed",
            )
    else:
        raise HTTPException(
            status_code=409,
            detail="An instruction cannot be moved back to issued",
        )
    instruction.status = data.status
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="instruction",
        aggregate_id=instruction.id,
        event_type=f"instruction.{data.status.value}",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "reference_number": instruction.reference_number,
            "status_before": before.value,
            "status_after": instruction.status.value,
        },
    )
    notify_user(
        session,
        user_id=instruction.issued_by_user_id,
        tenant_id=current_user.tenant_id
        if instruction.issued_by_user_id == current_user.id
        else (await _tenant_id_for_user(session, instruction.issued_by_user_id)),
        project_id=project_id,
        title=f"Instruction {instruction.reference_number} {data.status.value}",
        message=instruction.title,
        action_url=f"/projects/{project_id}?tab=instructions",
    )
    await session.commit()
    await session.refresh(instruction)
    return InstructionRead.model_validate(instruction)


async def _tenant_id_for_user(session: AsyncSession, user_id: UUID) -> UUID:
    tenant_id = await session.scalar(select(User.tenant_id).where(User.id == user_id))
    if tenant_id is None:
        raise HTTPException(status_code=404, detail="Instruction issuer not found")
    return tenant_id


@router.get(
    "/api/projects/{project_id}/variations",
    response_model=list[VariationRead],
)
async def read_variations(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[VariationRead]:
    membership = await require_project_membership(project_id, current_user, session)
    return [
        VariationRead.model_validate(item)
        for item in await list_variations(
            session,
            project_id,
            current_user,
            membership.role,
        )
    ]


@router.post(
    "/api/projects/{project_id}/variations",
    response_model=VariationRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_variation(
    project_id: UUID,
    data: VariationCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> VariationRead:
    membership = await require_project_membership(project_id, current_user, session)
    _require_role(
        membership.role,
        VARIATION_PROPOSERS,
        "Only a main contractor or subcontractor can propose a variation",
    )
    await _project_instruction(session, project_id, data.source_instruction_id)
    await _project_rfi(session, project_id, data.source_rfi_id)
    document_id = await _project_document(
        session,
        project_id,
        data.supporting_document_id,
    )
    variation = Variation(
        project_id=project_id,
        variation_number=data.variation_number,
        title=data.title,
        description=data.description,
        source_instruction_id=data.source_instruction_id,
        source_rfi_id=data.source_rfi_id,
        proposed_by_user_id=current_user.id,
        claimed_amount=data.claimed_amount,
        status=VariationStatus.PROPOSED,
        supporting_document_id=document_id,
    )
    session.add(variation)
    await session.flush()
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="variation",
        aggregate_id=variation.id,
        event_type="variation.proposed",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "variation_number": variation.variation_number,
            "status_before": None,
            "status_after": variation.status.value,
            "claimed_amount": str(variation.claimed_amount),
            "assessed_amount": None,
            "certified_amount": None,
        },
    )
    await session.commit()
    await session.refresh(variation)
    return VariationRead.model_validate(variation)


@router.patch(
    "/api/projects/{project_id}/variations/{variation_id}",
    response_model=VariationRead,
)
async def transition_variation(
    project_id: UUID,
    variation_id: UUID,
    data: VariationTransition,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> VariationRead:
    membership = await require_project_membership(project_id, current_user, session)
    variation = await _project_entity(
        session,
        Variation,
        project_id,
        variation_id,
        "Variation",
    )
    before = variation.status
    after = data.status
    if before is after:
        raise HTTPException(status_code=409, detail="Variation is already in this state")

    if before is VariationStatus.PROPOSED and after is VariationStatus.SUBMITTED:
        _require_role(
            membership.role,
            VARIATION_PROPOSERS,
            "Only the main contractor or subcontractor can submit a variation",
        )
        if (
            membership.role is ProjectRole.SUBCONTRACTOR
            and variation.proposed_by_user_id != current_user.id
        ):
            raise HTTPException(status_code=403, detail="You can only submit your own variation")
        variation.submitted_by_user_id = current_user.id
        variation.submitted_at = datetime.now(UTC)
        target_roles = {ProjectRole.QUANTITY_SURVEYOR}
    elif before is VariationStatus.SUBMITTED and after is VariationStatus.UNDER_REVIEW:
        _require_role(
            membership.role,
            {ProjectRole.QUANTITY_SURVEYOR},
            "Only the quantity surveyor can begin a variation assessment",
        )
        target_roles = VARIATION_PROPOSERS
    elif before is VariationStatus.UNDER_REVIEW and after is VariationStatus.ASSESSED:
        _require_role(
            membership.role,
            {ProjectRole.QUANTITY_SURVEYOR},
            "Only the quantity surveyor can assess a variation",
        )
        if data.assessed_amount is None:
            raise HTTPException(status_code=422, detail="Assessed amount is required")
        variation.assessed_amount = data.assessed_amount
        variation.qs_assessed_by_user_id = current_user.id
        variation.qs_assessed_at = datetime.now(UTC)
        target_roles = VARIATION_REVIEWERS
    elif before is VariationStatus.ASSESSED and after in {
        VariationStatus.APPROVED,
        VariationStatus.REJECTED,
    }:
        _require_role(
            membership.role,
            VARIATION_REVIEWERS,
            "Only an authorised main contractor or consultant can approve or reject",
        )
        if after is VariationStatus.REJECTED and not data.rejection_reason:
            raise HTTPException(status_code=422, detail="Rejection reason is required")
        variation.approved_by_user_id = current_user.id
        variation.approved_at = datetime.now(UTC)
        variation.rejection_reason = data.rejection_reason
        target_roles = VARIATION_PROPOSERS | {ProjectRole.QUANTITY_SURVEYOR}
    elif before is VariationStatus.APPROVED and after is VariationStatus.CERTIFIED:
        _require_role(
            membership.role,
            {ProjectRole.MAIN_CONTRACTOR, ProjectRole.QUANTITY_SURVEYOR},
            "Only the main contractor or quantity surveyor can certify a variation",
        )
        if data.certified_amount is None:
            raise HTTPException(status_code=422, detail="Certified amount is required")
        assessment_ceiling = (
            variation.assessed_amount
            if variation.assessed_amount is not None
            else variation.claimed_amount
        )
        if data.certified_amount > assessment_ceiling:
            raise HTTPException(
                status_code=422,
                detail="Certified amount cannot exceed the assessed amount",
            )
        if data.payment_certificate_id is not None:
            certificate = await _project_entity(
                session,
                PaymentCertificate,
                project_id,
                data.payment_certificate_id,
                "Payment certificate",
            )
            variation.payment_certificate_id = certificate.id
        variation.certified_amount = data.certified_amount
        target_roles = VARIATION_PROPOSERS
    else:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot move a {before.value} variation to {after.value}",
        )

    variation.status = after
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="variation",
        aggregate_id=variation.id,
        event_type=f"variation.{after.value}",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "variation_number": variation.variation_number,
            "status_before": before.value,
            "status_after": after.value,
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
            "payment_certificate_id": (
                str(variation.payment_certificate_id)
                if variation.payment_certificate_id
                else None
            ),
            "rejection_reason": variation.rejection_reason,
        },
    )
    await notify_project_roles(
        session,
        project_id=project_id,
        roles=target_roles,
        actor_user_id=current_user.id,
        title=f"Variation {variation.variation_number} {after.value.replace('_', ' ')}",
        message=variation.title,
        action_url=f"/projects/{project_id}?tab=variations",
    )
    await session.commit()
    await session.refresh(variation)
    return VariationRead.model_validate(variation)


@router.get(
    "/api/projects/{project_id}/payment-applications",
    response_model=list[PaymentApplicationRead],
)
async def read_payment_applications(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PaymentApplicationRead]:
    membership = await require_project_membership(project_id, current_user, session)
    return [
        PaymentApplicationRead.model_validate(item)
        for item in await list_payment_applications(
            session,
            project_id,
            current_user,
            membership.role,
        )
    ]


@router.post(
    "/api/projects/{project_id}/payment-applications",
    response_model=PaymentApplicationRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_payment_application(
    project_id: UUID,
    data: PaymentApplicationCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentApplicationRead:
    membership = await require_project_membership(project_id, current_user, session)
    _require_role(
        membership.role,
        VARIATION_PROPOSERS,
        "Only the main contractor or subcontractor can submit a payment application",
    )
    application = PaymentApplication(
        project_id=project_id,
        application_number=data.application_number,
        period_start=data.period_start,
        period_end=data.period_end,
        submitted_by_user_id=current_user.id,
        claimed_amount=data.claimed_amount,
        status=PaymentApplicationStatus.SUBMITTED,
        notes=data.notes,
    )
    session.add(application)
    await session.flush()
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="payment_application",
        aggregate_id=application.id,
        event_type="payment_application.submitted",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "application_number": application.application_number,
            "status_before": None,
            "status_after": application.status.value,
            "claimed_amount": str(application.claimed_amount),
        },
    )
    await notify_project_roles(
        session,
        project_id=project_id,
        roles={ProjectRole.QUANTITY_SURVEYOR},
        actor_user_id=current_user.id,
        title=f"Payment application {application.application_number} submitted",
        message=f"Claimed amount: {application.claimed_amount}",
        action_url=f"/projects/{project_id}?tab=payments",
    )
    await session.commit()
    await session.refresh(application)
    return PaymentApplicationRead.model_validate(application)


@router.patch(
    "/api/projects/{project_id}/payment-applications/{application_id}",
    response_model=PaymentApplicationRead,
)
async def transition_payment_application(
    project_id: UUID,
    application_id: UUID,
    data: PaymentApplicationUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentApplicationRead:
    membership = await require_project_membership(project_id, current_user, session)
    _require_role(
        membership.role,
        {ProjectRole.QUANTITY_SURVEYOR},
        "Only the quantity surveyor can review payment applications",
    )
    application = await _project_entity(
        session,
        PaymentApplication,
        project_id,
        application_id,
        "Payment application",
    )
    before = application.status
    allowed = {
        (PaymentApplicationStatus.SUBMITTED, PaymentApplicationStatus.UNDER_REVIEW),
        (PaymentApplicationStatus.UNDER_REVIEW, PaymentApplicationStatus.REJECTED),
    }
    if (before, data.status) not in allowed:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot move an application from {before.value} to {data.status.value}",
        )
    application.status = data.status
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="payment_application",
        aggregate_id=application.id,
        event_type=f"payment_application.{data.status.value}",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "application_number": application.application_number,
            "status_before": before.value,
            "status_after": data.status.value,
            "claimed_amount": str(application.claimed_amount),
        },
    )
    notify_user(
        session,
        user_id=application.submitted_by_user_id,
        tenant_id=await _tenant_id_for_user(session, application.submitted_by_user_id),
        project_id=project_id,
        title=f"Payment application {application.application_number} {data.status.value.replace('_', ' ')}",
        message=f"Claimed amount: {application.claimed_amount}",
        action_url=f"/projects/{project_id}?tab=payments",
    )
    await session.commit()
    await session.refresh(application)
    return PaymentApplicationRead.model_validate(application)


@router.get(
    "/api/projects/{project_id}/payment-certificates",
    response_model=list[PaymentCertificateRead],
)
async def read_payment_certificates(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PaymentCertificateRead]:
    membership = await require_project_membership(project_id, current_user, session)
    return [
        PaymentCertificateRead.model_validate(item)
        for item in await list_payment_certificates(
            session,
            project_id,
            current_user,
            membership.role,
        )
    ]


@router.post(
    "/api/projects/{project_id}/payment-certificates",
    response_model=PaymentCertificateRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_payment_certificate(
    project_id: UUID,
    data: PaymentCertificateCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentCertificateRead:
    membership = await require_project_membership(project_id, current_user, session)
    _require_role(
        membership.role,
        {ProjectRole.QUANTITY_SURVEYOR},
        "Only the quantity surveyor can certify a payment application",
    )
    application = await _project_entity(
        session,
        PaymentApplication,
        project_id,
        data.payment_application_id,
        "Payment application",
    )
    if application.status is not PaymentApplicationStatus.UNDER_REVIEW:
        raise HTTPException(
            status_code=409,
            detail="The payment application must be under review before certification",
        )
    if data.certified_amount > application.claimed_amount:
        raise HTTPException(
            status_code=422,
            detail="Certified amount cannot exceed the application claim",
        )
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    calculated_retention = (
        data.certified_amount * project.retention_percentage / Decimal("100")
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    retention_amount = (
        data.retention_amount
        if data.retention_amount is not None
        else calculated_retention
    )
    if retention_amount > data.certified_amount:
        raise HTTPException(
            status_code=422,
            detail="Retention cannot exceed the certified amount",
        )
    certificate = PaymentCertificate(
        project_id=project_id,
        payment_application_id=application.id,
        certificate_number=data.certificate_number,
        certified_amount=data.certified_amount,
        retention_amount=retention_amount,
        certified_by_user_id=current_user.id,
        status=PaymentCertificateStatus.ISSUED,
    )
    before = application.status
    application.status = PaymentApplicationStatus.CERTIFIED
    session.add(certificate)
    await session.flush()
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="payment_application",
        aggregate_id=application.id,
        event_type="payment_application.certified",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "application_number": application.application_number,
            "status_before": before.value,
            "status_after": application.status.value,
            "claimed_amount": str(application.claimed_amount),
            "certificate_id": str(certificate.id),
            "certified_amount": str(certificate.certified_amount),
            "retention_amount": str(certificate.retention_amount),
        },
    )
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="payment_certificate",
        aggregate_id=certificate.id,
        event_type="payment_certificate.issued",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "certificate_number": certificate.certificate_number,
            "status_before": None,
            "status_after": certificate.status.value,
            "certified_amount": str(certificate.certified_amount),
            "retention_amount": str(certificate.retention_amount),
        },
    )
    notify_user(
        session,
        user_id=application.submitted_by_user_id,
        tenant_id=await _tenant_id_for_user(session, application.submitted_by_user_id),
        project_id=project_id,
        title=f"Payment application {application.application_number} certified",
        message=(
            f"Certificate {certificate.certificate_number}: "
            f"{certificate.certified_amount} {project.currency}"
        ),
        action_url=f"/projects/{project_id}?tab=payments",
    )
    await session.commit()
    await session.refresh(certificate)
    return PaymentCertificateRead.model_validate(certificate)


@router.patch(
    "/api/projects/{project_id}/payment-certificates/{certificate_id}",
    response_model=PaymentCertificateRead,
)
async def update_payment_certificate(
    project_id: UUID,
    certificate_id: UUID,
    data: PaymentCertificateUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentCertificateRead:
    membership = await require_project_membership(project_id, current_user, session)
    _require_role(
        membership.role,
        {ProjectRole.MAIN_CONTRACTOR},
        "Only the main contractor can track certificate payment or dispute it",
    )
    certificate = await _project_entity(
        session,
        PaymentCertificate,
        project_id,
        certificate_id,
        "Payment certificate",
    )
    before = certificate.status
    if before is not PaymentCertificateStatus.ISSUED or data.status not in {
        PaymentCertificateStatus.PAID_TRACKED,
        PaymentCertificateStatus.DISPUTED,
    }:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot move a {before.value} certificate to {data.status.value}",
        )
    certificate.status = data.status
    certificate.payment_status_reference = data.payment_status_reference
    emit_commercial_event(
        session,
        project_id=project_id,
        aggregate_type="payment_certificate",
        aggregate_id=certificate.id,
        event_type=f"payment_certificate.{data.status.value}",
        actor=current_user,
        actor_role=membership.role,
        payload={
            "certificate_number": certificate.certificate_number,
            "status_before": before.value,
            "status_after": data.status.value,
            "certified_amount": str(certificate.certified_amount),
            "retention_amount": str(certificate.retention_amount),
            "payment_status_reference": certificate.payment_status_reference,
        },
    )
    await session.commit()
    await session.refresh(certificate)
    return PaymentCertificateRead.model_validate(certificate)


@router.get(
    "/api/projects/{project_id}/commercial-summary",
    response_model=CommercialSummary,
)
async def read_commercial_summary(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommercialSummary:
    membership = await require_project_membership(project_id, current_user, session)
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    variations_query = select(Variation).where(Variation.project_id == project_id)
    if membership.role is ProjectRole.SUBCONTRACTOR:
        variations_query = variations_query.where(
            (Variation.proposed_by_user_id == current_user.id)
            | (Variation.submitted_by_user_id == current_user.id),
        )
    variations = list((await session.scalars(variations_query)).all())
    approved_variations = sum(
        (
            item.assessed_amount
            if item.assessed_amount is not None
            else item.claimed_amount
        )
        for item in variations
        if item.status in {VariationStatus.APPROVED, VariationStatus.CERTIFIED}
    )
    pending = [
        item for item in variations if item.status in VARIATION_PENDING
    ]
    pending_variations = sum(item.claimed_amount for item in pending)
    certificates_query = select(PaymentCertificate).where(
        PaymentCertificate.project_id == project_id,
    )
    if membership.role is ProjectRole.SUBCONTRACTOR:
        certificates_query = certificates_query.join(
            PaymentApplication,
            PaymentApplication.id == PaymentCertificate.payment_application_id,
        ).where(PaymentApplication.submitted_by_user_id == current_user.id)
    certificates = list((await session.scalars(certificates_query)).all())
    certified_to_date = sum(
        (item.certified_amount for item in certificates),
        start=Decimal("0"),
    )
    retention_held = sum(
        (item.retention_amount for item in certificates),
        start=Decimal("0"),
    )
    open_rfis = await session.scalar(
        select(func.count(RFI.id)).where(
            RFI.project_id == project_id,
            RFI.status == RFIStatus.OPEN,
        ),
    )
    pending_instructions = await session.scalar(
        select(func.count(Instruction.id)).where(
            Instruction.project_id == project_id,
            Instruction.status == InstructionStatus.ISSUED,
        ),
    )
    return CommercialSummary(
        original_contract_sum=project.original_contract_sum,
        approved_variations=approved_variations,
        pending_variations=pending_variations,
        revised_contract_sum=project.original_contract_sum + approved_variations,
        certified_to_date=certified_to_date,
        retention_held=retention_held,
        outstanding_variations=[
            OutstandingVariation(
                id=item.id,
                variation_number=item.variation_number,
                title=item.title,
                status=item.status,
                claimed_amount=item.claimed_amount,
            )
            for item in pending
        ],
        open_rfis_count=open_rfis or 0,
        pending_instructions_count=pending_instructions or 0,
    )


@router.get("/api/notifications", response_model=list[NotificationRead])
async def read_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[NotificationRead]:
    query = select(Notification).where(
        Notification.user_id == current_user.id,
        Notification.tenant_id == current_user.tenant_id,
    )
    if unread_only:
        query = query.where(Notification.is_read.is_(False))
    notifications = await session.scalars(
        query.order_by(Notification.created_at.desc(), Notification.id).limit(limit),
    )
    return [
        NotificationRead.model_validate(item)
        for item in notifications.all()
    ]


@router.patch(
    "/api/notifications/{notification_id}",
    response_model=NotificationRead,
)
async def update_notification(
    notification_id: UUID,
    data: NotificationUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationRead:
    notification = await session.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
            Notification.tenant_id == current_user.tenant_id,
        ),
    )
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = data.is_read
    await session.commit()
    await session.refresh(notification)
    return NotificationRead.model_validate(notification)
