from uuid import UUID

from datetime import UTC, datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.api.project_access import require_project_membership
from app.models.commercial_record import CommercialRecord
from app.models.enums import CommercialStage, CommercialStatus, ProjectRole
from app.models.outbox_event import OutboxEvent
from app.models.user import User
from app.repositories.projects import list_project_commercial_records
from app.schemas.projects import CommercialRecordCreate, CommercialRecordRead, CommercialRecordUpdate

router = APIRouter(prefix="/api/projects/{project_id}/commercial-records", tags=["commercial"])

EXPECTED_PREDECESSORS = {
    CommercialStage.INSTRUCTION: None,
    CommercialStage.VARIATION: (
        CommercialStage.INSTRUCTION,
        CommercialStatus.ISSUED,
    ),
    CommercialStage.PAYMENT_APPLICATION: (
        CommercialStage.VARIATION,
        CommercialStatus.APPROVED,
    ),
    CommercialStage.CERTIFICATE: (
        CommercialStage.PAYMENT_APPLICATION,
        CommercialStatus.APPROVED,
    ),
    CommercialStage.PAYMENT: (
        CommercialStage.CERTIFICATE,
        CommercialStatus.ISSUED,
    ),
}

TRANSITIONS = {
    CommercialStage.INSTRUCTION: {
        CommercialStatus.DRAFT: {CommercialStatus.ISSUED},
    },
    CommercialStage.VARIATION: {
        CommercialStatus.DRAFT: {CommercialStatus.SUBMITTED},
        CommercialStatus.SUBMITTED: {
            CommercialStatus.APPROVED,
            CommercialStatus.REJECTED,
        },
    },
    CommercialStage.PAYMENT_APPLICATION: {
        CommercialStatus.DRAFT: {CommercialStatus.SUBMITTED},
        CommercialStatus.SUBMITTED: {
            CommercialStatus.APPROVED,
            CommercialStatus.REJECTED,
        },
    },
    CommercialStage.CERTIFICATE: {
        CommercialStatus.DRAFT: {CommercialStatus.ISSUED},
    },
    CommercialStage.PAYMENT: {
        CommercialStatus.DRAFT: {CommercialStatus.PAID},
    },
}


@router.get("", response_model=list[CommercialRecordRead])
async def read_commercial_records(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[CommercialRecordRead]:
    await require_project_membership(project_id, current_user, session)
    return [
        CommercialRecordRead.model_validate(record)
        for record in await list_project_commercial_records(session, project_id)
    ]


@router.post("", response_model=CommercialRecordRead, status_code=status.HTTP_201_CREATED)
async def create_commercial_record(
    project_id: UUID,
    data: CommercialRecordCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommercialRecordRead:
    membership = await require_project_membership(project_id, current_user, session)
    if (
        membership.role is not ProjectRole.MAIN_CONTRACTOR
        and data.stage not in {
            CommercialStage.VARIATION,
            CommercialStage.PAYMENT_APPLICATION,
        }
    ):
        raise HTTPException(
            status_code=403,
            detail="This project role cannot create that commercial record",
        )
    expected = EXPECTED_PREDECESSORS[data.stage]
    predecessor = None
    if expected is None:
        if data.predecessor_id is not None:
            raise HTTPException(
                status_code=422,
                detail="Instructions cannot have a predecessor",
            )
    else:
        if data.predecessor_id is None:
            raise HTTPException(
                status_code=422,
                detail="Select the preceding commercial record",
            )
        predecessor = await session.scalar(
            select(CommercialRecord).where(
                CommercialRecord.id == data.predecessor_id,
                CommercialRecord.project_id == project_id,
            ),
        )
        if predecessor is None:
            raise HTTPException(
                status_code=404,
                detail="Preceding record not found in this project",
            )
        expected_stage, expected_status = expected
        if (
            predecessor.stage is not expected_stage
            or predecessor.status is not expected_status
        ):
            raise HTTPException(
                status_code=409,
                detail=f"This record requires an {expected_status.value} {expected_stage.value.replace('_', ' ')}",
            )

    record = CommercialRecord(
        project_id=project_id,
        stage=data.stage,
        predecessor_id=data.predecessor_id,
        title=data.title,
        description=data.description,
        amount=data.amount,
        currency=data.currency,
        due_date=data.due_date,
        created_by_user_id=current_user.id,
    )
    session.add(record)
    await session.flush()
    session.add(
        OutboxEvent(
            aggregate_type=f"commercial.{record.stage.value}",
            aggregate_id=record.id,
            event_type=f"commercial.{record.stage.value}.created",
            payload={
                "record_id": str(record.id),
                "project_id": str(project_id),
                "stage": record.stage.value,
                "predecessor_id": (
                    str(record.predecessor_id) if record.predecessor_id else None
                ),
                "created_by": str(current_user.id),
            },
        ),
    )
    await session.commit()
    await session.refresh(record)
    return CommercialRecordRead.model_validate(record)


@router.patch("/{record_id}", response_model=CommercialRecordRead)
async def update_commercial_record(
    project_id: UUID,
    record_id: UUID,
    data: CommercialRecordUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommercialRecordRead:
    membership = await require_project_membership(project_id, current_user, session)
    record = await session.scalar(
        select(CommercialRecord).where(
            CommercialRecord.id == record_id,
            CommercialRecord.project_id == project_id,
        ),
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Commercial record not found")
    if (
        data.payment_reference is not None
        and record.stage is not CommercialStage.PAYMENT
    ):
        raise HTTPException(
            status_code=422,
            detail="Payment references only apply to payment records",
        )
    permitted = TRANSITIONS[record.stage].get(record.status, set())
    if data.status not in permitted:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot change {record.stage.value.replace('_', ' ')} from {record.status.value} to {data.status.value}",
        )
    if (
        data.status
        in {CommercialStatus.ISSUED, CommercialStatus.APPROVED, CommercialStatus.REJECTED, CommercialStatus.PAID}
        and membership.role is not ProjectRole.MAIN_CONTRACTOR
    ):
        raise HTTPException(
            status_code=403,
            detail="Only the main contractor can approve, issue, reject, or record payment",
        )
    previous_status = record.status
    record.status = data.status
    if data.status is CommercialStatus.PAID:
        record.payment_reference = data.payment_reference
        record.paid_at = datetime.now(UTC)
    session.add(
        OutboxEvent(
            aggregate_type=f"commercial.{record.stage.value}",
            aggregate_id=record.id,
            event_type=f"commercial.{record.stage.value}.status_changed",
            payload={
                "record_id": str(record.id),
                "project_id": str(project_id),
                "from_status": previous_status.value,
                "to_status": record.status.value,
                "changed_by": str(current_user.id),
                "payment_reference": record.payment_reference,
            },
        ),
    )
    await session.commit()
    await session.refresh(record)
    return CommercialRecordRead.model_validate(record)
