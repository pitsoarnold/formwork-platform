from uuid import UUID

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_db
from app.api.project_access import require_project_admin, require_project_membership
from app.models.document import Document
from app.models.commercial_record import CommercialRecord
from app.models.document_revision import DocumentRevision
from app.models.enums import (
    DocumentStatus,
    ProjectRole,
    ProjectStatus,
    RFIStatus,
)
from app.models.outbox_event import OutboxEvent
from app.models.project import Project
from app.models.project_membership import ProjectMembership
from app.models.rfi import RFI
from app.models.user import User
from app.repositories.projects import (
    get_project,
    list_project_documents,
    list_project_commercial_records,
    list_project_rfis,
    list_user_projects,
)
from app.services.commercial_events import notify_project_roles, notify_user
from app.schemas.projects import (
    CommercialRecordRead,
    DocumentCreate,
    DocumentRevisionCreate,
    DocumentRevisionRead,
    DocumentRead,
    CommercialRecordRead,
    ProjectCreate,
    ProjectDetail,
    ProjectRead,
    ProjectUpdate,
    RFICreate,
    RFIRead,
    RFIUpdate,
)

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
    project = Project(
        name=data.name,
        reference=data.reference,
        status=ProjectStatus.ACTIVE,
        original_contract_sum=data.original_contract_sum,
        retention_percentage=data.retention_percentage,
        currency=data.currency,
    )
    session.add(project)
    await session.flush()
    membership = ProjectMembership(
        project_id=project.id,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        role=data.creator_role,
    )
    session.add_all(
        [
            membership,
            OutboxEvent(
                aggregate_type="project",
                aggregate_id=project.id,
                event_type="project.created",
                payload={
                    "project_id": str(project.id),
                    "tenant_id": str(current_user.tenant_id),
                    "created_by": str(current_user.id),
                    "creator_role": data.creator_role.value,
                    "name": project.name,
                    "reference": project.reference,
                },
            ),
        ],
    )
    await session.commit()
    await session.refresh(project)
    return ProjectRead.model_validate(
        {**project.__dict__, "role": data.creator_role},
    )


@router.get("", response_model=list[ProjectRead])
async def read_projects(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ProjectRead]:
    projects = await list_user_projects(session, current_user)
    return [
        ProjectRead.model_validate(
            {**project.__dict__, "role": role},
        )
        for project, role in projects
    ]


@router.get("/{project_id}", response_model=ProjectDetail)
async def read_project(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectDetail:
    membership = await require_project_membership(
        project_id,
        current_user,
        session,
    )
    project = await get_project(session, project_id)
    assert project is not None
    return ProjectDetail(
        **ProjectRead.model_validate(
            {**project.__dict__, "role": membership.role},
        ).model_dump(),
        documents=[
            DocumentRead.model_validate(document)
            for document in await list_project_documents(session, project_id)
        ],
        rfis=[
            RFIRead.model_validate(rfi)
            for rfi in await list_project_rfis(session, project_id)
        ],
        commercial_records=[
            CommercialRecordRead.model_validate(record)
            for record in await list_project_commercial_records(session, project_id)
        ],
    )


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: UUID,
    data: ProjectUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
    membership = await require_project_admin(project_id, current_user, session)
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=422,
            detail="Provide at least one project field to update",
        )
    project = await get_project(session, project_id)
    assert project is not None
    for field, value in updates.items():
        setattr(project, field, value)
    session.add(
        OutboxEvent(
            aggregate_type="project",
            aggregate_id=project.id,
            event_type="project.updated",
            actor_user_id=current_user.id,
            actor_role=membership.role.value,
            tenant_id=current_user.tenant_id,
            payload={
                "project_id": str(project.id),
                "updated_fields": sorted(updates.keys()),
                "updated_by": str(current_user.id),
            },
        ),
    )
    await session.commit()
    await session.refresh(project)
    return ProjectRead.model_validate(
        {**project.__dict__, "role": membership.role},
    )


@router.get("/{project_id}/documents", response_model=list[DocumentRead])
async def read_documents(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DocumentRead]:
    await require_project_membership(project_id, current_user, session)
    return [
        DocumentRead.model_validate(document)
        for document in await list_project_documents(session, project_id)
    ]


@router.post(
    "/{project_id}/documents",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_document(
    project_id: UUID,
    data: DocumentCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentRead:
    membership = await require_project_membership(project_id, current_user, session)
    if membership.role not in {
        ProjectRole.MAIN_CONTRACTOR,
        ProjectRole.QUANTITY_SURVEYOR,
        ProjectRole.CONSULTANT,
        ProjectRole.PRINCIPAL_AGENT,
    }:
        raise HTTPException(
            status_code=403,
            detail="You are not authorised to register project documents",
        )
    document = Document(
        project_id=project_id,
        originating_tenant_id=current_user.tenant_id,
        title=data.title,
        file_url=str(data.file_url),
        revision=1,
        status=DocumentStatus.CURRENT,
    )
    session.add(document)
    await session.flush()
    revision = DocumentRevision(
        document_id=document.id,
        revision=1,
        title=document.title,
        file_url=document.file_url,
        created_by_user_id=current_user.id,
    )
    session.add(revision)
    session.add_all(
        [
            OutboxEvent(
                aggregate_type="document",
                aggregate_id=document.id,
                event_type="document.created",
                payload={
                    "document_id": str(document.id),
                    "project_id": str(project_id),
                    "created_by": str(current_user.id),
                    "title": document.title,
                    "revision": document.revision,
                },
            ),
            OutboxEvent(
                aggregate_type="document",
                aggregate_id=document.id,
                event_type="document.revision.created",
                payload={
                    "document_id": str(document.id),
                    "project_id": str(project_id),
                    "revision": document.revision,
                    "created_by": str(current_user.id),
                },
            ),
        ],
    )
    await session.commit()
    await session.refresh(document, attribute_names=["originating_tenant"])
    return DocumentRead.model_validate(
        {
            **document.__dict__,
            "originating_tenant_name": document.originating_tenant_name,
            "revision_history": [revision],
        },
    )


@router.post(
    "/{project_id}/documents/{document_id}/revisions",
    response_model=DocumentRevisionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_document_revision(
    project_id: UUID,
    document_id: UUID,
    data: DocumentRevisionCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentRevisionRead:
    membership = await require_project_membership(project_id, current_user, session)
    if membership.role not in {
        ProjectRole.MAIN_CONTRACTOR,
        ProjectRole.QUANTITY_SURVEYOR,
        ProjectRole.CONSULTANT,
        ProjectRole.PRINCIPAL_AGENT,
    }:
        raise HTTPException(
            status_code=403,
            detail="You are not authorised to issue document revisions",
        )
    document = await session.scalar(
        select(Document)
        .options(selectinload(Document.revision_history))
        .where(
            Document.id == document_id,
            Document.project_id == project_id,
        ),
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status is DocumentStatus.ARCHIVED:
        raise HTTPException(
            status_code=409,
            detail="Archived documents cannot receive new revisions",
        )
    document.status = DocumentStatus.SUPERSEDED
    revision = DocumentRevision(
        document_id=document.id,
        revision=document.revision + 1,
        title=data.title,
        file_url=str(data.file_url),
        created_by_user_id=current_user.id,
    )
    document.revision_history.append(revision)
    document.title = data.title
    document.file_url = str(data.file_url)
    document.revision = revision.revision
    document.status = DocumentStatus.CURRENT
    session.add(
        OutboxEvent(
            aggregate_type="document",
            aggregate_id=document.id,
            event_type="document.revision.created",
            payload={
                "document_id": str(document.id),
                "project_id": str(project_id),
                "revision": revision.revision,
                "created_by": str(current_user.id),
            },
        ),
    )
    await session.commit()
    await session.refresh(revision)
    return DocumentRevisionRead.model_validate(revision)


@router.delete(
    "/{project_id}/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def archive_document(
    project_id: UUID,
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    membership = await require_project_membership(project_id, current_user, session)
    if membership.role not in {
        ProjectRole.MAIN_CONTRACTOR,
        ProjectRole.QUANTITY_SURVEYOR,
        ProjectRole.CONSULTANT,
        ProjectRole.PRINCIPAL_AGENT,
    }:
        raise HTTPException(
            status_code=403,
            detail="You are not authorised to archive project documents",
        )
    document = await session.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.project_id == project_id,
        ),
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status is DocumentStatus.ARCHIVED:
        raise HTTPException(status_code=409, detail="Document is already archived")
    document.status = DocumentStatus.ARCHIVED
    session.add(
        OutboxEvent(
            aggregate_type="document",
            aggregate_id=document.id,
            event_type="document.archived",
            payload={
                "document_id": str(document.id),
                "project_id": str(project_id),
                "archived_by": str(current_user.id),
            },
        ),
    )
    await session.commit()


@router.post(
    "/{project_id}/documents/{document_id}/restore",
    response_model=DocumentRead,
)
async def restore_document(
    project_id: UUID,
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentRead:
    membership = await require_project_membership(project_id, current_user, session)
    if membership.role not in {
        ProjectRole.MAIN_CONTRACTOR,
        ProjectRole.QUANTITY_SURVEYOR,
        ProjectRole.CONSULTANT,
        ProjectRole.PRINCIPAL_AGENT,
    }:
        raise HTTPException(
            status_code=403,
            detail="You are not authorised to restore project documents",
        )
    document = await session.scalar(
        select(Document)
        .options(selectinload(Document.revision_history))
        .where(
            Document.id == document_id,
            Document.project_id == project_id,
        ),
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status is not DocumentStatus.ARCHIVED:
        raise HTTPException(
            status_code=409,
            detail="Only archived documents can be restored",
        )
    document.status = DocumentStatus.CURRENT
    session.add(
        OutboxEvent(
            aggregate_type="document",
            aggregate_id=document.id,
            event_type="document.restored",
            payload={
                "document_id": str(document.id),
                "project_id": str(project_id),
                "restored_by": str(current_user.id),
            },
        ),
    )
    await session.commit()
    return DocumentRead.model_validate(document)


@router.get("/{project_id}/rfis", response_model=list[RFIRead])
async def read_rfis(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RFIRead]:
    await require_project_membership(project_id, current_user, session)
    return [
        RFIRead.model_validate(rfi)
        for rfi in await list_project_rfis(session, project_id)
    ]


@router.post(
    "/{project_id}/rfis",
    response_model=RFIRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_rfi(
    project_id: UUID,
    data: RFICreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RFIRead:
    membership = await require_project_membership(project_id, current_user, session)
    if membership.role not in {
        ProjectRole.MAIN_CONTRACTOR,
        ProjectRole.SUBCONTRACTOR,
    }:
        raise HTTPException(
            status_code=403,
            detail="Only the main contractor or subcontractor can raise an RFI",
        )
    document = await session.scalar(
        select(Document).where(
            Document.id == data.document_id,
            Document.project_id == project_id,
        ),
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found in this project",
        )
    if document.status is DocumentStatus.ARCHIVED:
        raise HTTPException(
            status_code=409,
            detail="Archived documents cannot be linked to new RFIs",
        )
    rfi = RFI(
        project_id=project_id,
        document_id=document.id,
        title=data.title,
        description=data.description,
        status=RFIStatus.OPEN,
    )
    session.add(rfi)
    await session.flush()
    session.add(
        OutboxEvent(
            aggregate_type="rfi",
            aggregate_id=rfi.id,
            event_type="rfi.created",
            payload={
                "rfi_id": str(rfi.id),
                "project_id": str(project_id),
                "document_id": str(document.id),
                "created_by": str(current_user.id),
            },
        ),
    )
    await session.commit()
    await session.refresh(rfi)
    return RFIRead.model_validate(rfi)


@router.patch(
    "/{project_id}/rfis/{rfi_id}",
    response_model=RFIRead,
)
async def update_rfi(
    project_id: UUID,
    rfi_id: UUID,
    data: RFIUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RFIRead:
    membership = await require_project_membership(project_id, current_user, session)
    rfi = await session.scalar(
        select(RFI).where(
            RFI.id == rfi_id,
            RFI.project_id == project_id,
        ),
    )
    if rfi is None:
        raise HTTPException(status_code=404, detail="RFI not found")
    previous_assignee = rfi.assigned_to_user_id
    previous_response = rfi.response
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail="Provide an RFI response or status")
    if "response" in updates:
        if membership.role not in {
            ProjectRole.MAIN_CONTRACTOR,
            ProjectRole.QUANTITY_SURVEYOR,
            ProjectRole.CONSULTANT,
            ProjectRole.PRINCIPAL_AGENT,
        }:
            raise HTTPException(
                status_code=403,
                detail="Only the main contractor or consultant can respond to an RFI",
            )
        if updates["response"] is None:
            raise HTTPException(status_code=422, detail="A response cannot be cleared")
        rfi.response = updates["response"]
        rfi.responded_by_user_id = current_user.id
        rfi.responded_at = datetime.now(UTC)
    if "assigned_to_user_id" in updates:
        if membership.role is not ProjectRole.MAIN_CONTRACTOR:
            raise HTTPException(
                status_code=403,
                detail="Only the main contractor can assign an RFI",
            )
        assigned_user_id = updates["assigned_to_user_id"]
        if assigned_user_id is not None:
            assigned_membership = await session.scalar(
                select(ProjectMembership).where(
                    ProjectMembership.project_id == project_id,
                    ProjectMembership.user_id == assigned_user_id,
                ),
            )
            if assigned_membership is None:
                raise HTTPException(
                    status_code=422,
                    detail="The assignee must be a member of this project",
                )
        rfi.assigned_to_user_id = assigned_user_id
        if assigned_user_id is not None and assigned_user_id != previous_assignee:
            assigned_user = await session.get(User, assigned_user_id)
            if assigned_user is not None:
                notify_user(
                    session,
                    user_id=assigned_user.id,
                    tenant_id=assigned_user.tenant_id,
                    project_id=project_id,
                    title="RFI assigned to you",
                    message=rfi.title,
                    action_url=f"/projects/{project_id}?tab=rfis",
                )
    if "status" in updates:
        new_status = updates["status"]
        if new_status is not rfi.status and membership.role not in {
            ProjectRole.MAIN_CONTRACTOR,
            ProjectRole.PRINCIPAL_AGENT,
        }:
            raise HTTPException(
                status_code=403,
                detail="Only the main contractor or principal agent can change RFI status",
            )
        if new_status is RFIStatus.CLOSED and not rfi.response:
            raise HTTPException(
                status_code=409,
                detail="Respond to the RFI before closing it",
            )
        rfi.status = new_status
        rfi.closed_at = datetime.now(UTC) if new_status is RFIStatus.CLOSED else None
    if rfi.response != previous_response:
        await notify_project_roles(
            session,
            project_id=project_id,
            roles={
                ProjectRole.MAIN_CONTRACTOR,
                ProjectRole.QUANTITY_SURVEYOR,
                ProjectRole.CONSULTANT,
                ProjectRole.PRINCIPAL_AGENT,
            },
            actor_user_id=current_user.id,
            title="RFI response added",
            message=rfi.title,
            action_url=f"/projects/{project_id}?tab=rfis",
        )
    session.add(
        OutboxEvent(
            aggregate_type="rfi",
            aggregate_id=rfi.id,
            event_type="rfi.updated",
            payload={
                "rfi_id": str(rfi.id),
                "project_id": str(project_id),
                "status": rfi.status.value,
                "responded_by": str(current_user.id) if rfi.response else None,
                "assigned_to": (
                    str(rfi.assigned_to_user_id)
                    if rfi.assigned_to_user_id
                    else None
                ),
                "updated_by": str(current_user.id),
            },
        ),
    )
    await session.commit()
    await session.refresh(rfi)
    return RFIRead.model_validate(rfi)


