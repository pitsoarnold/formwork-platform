import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.api.project_access import require_project_admin, require_project_membership
from app.models.enums import ProjectRole
from app.models.outbox_event import OutboxEvent
from app.models.project import Project
from app.models.project_invitation import ProjectInvitation
from app.models.project_membership import ProjectMembership
from app.models.user import User
from app.services.commercial_events import notify_user
from app.schemas.projects import (
    InvitationDetails,
    ProjectInvitationCreate,
    ProjectInvitationCreated,
    ProjectInvitationRead,
    ProjectMemberRead,
)
from app.services.project_invitations import (
    accept_project_invitation,
    get_valid_invitation,
    hash_invitation_token,
)

router = APIRouter(tags=["project team"])


@router.get(
    "/api/projects/{project_id}/members",
    response_model=list[ProjectMemberRead],
)
async def read_project_members(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ProjectMemberRead]:
    await require_project_membership(project_id, current_user, session)
    rows = await session.execute(
        select(ProjectMembership, User.email)
        .join(User, User.id == ProjectMembership.user_id)
        .where(ProjectMembership.project_id == project_id)
        .order_by(ProjectMembership.created_at, User.email),
    )
    return [
        ProjectMemberRead(
            user_id=membership.user_id,
            email=email,
            tenant_id=membership.tenant_id,
            role=membership.role,
            created_at=membership.created_at,
        )
        for membership, email in rows.all()
    ]


@router.post(
    "/api/projects/{project_id}/invitations",
    response_model=ProjectInvitationCreated,
    status_code=status.HTTP_201_CREATED,
)
async def create_project_invitation(
    project_id: UUID,
    data: ProjectInvitationCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectInvitationCreated:
    await require_project_admin(project_id, current_user, session)
    if data.role is ProjectRole.MAIN_CONTRACTOR:
        existing_mc = await session.scalar(
            select(ProjectMembership.id).where(
                ProjectMembership.project_id == project_id,
                ProjectMembership.role == ProjectRole.MAIN_CONTRACTOR,
            ),
        )
        if existing_mc is not None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="This project already has a main contractor",
            )
        pending_mc = await session.scalar(
            select(ProjectInvitation.id).where(
                ProjectInvitation.project_id == project_id,
                ProjectInvitation.role == ProjectRole.MAIN_CONTRACTOR,
                ProjectInvitation.accepted_at.is_(None),
                ProjectInvitation.email != str(data.email),
            ),
        )
        if pending_mc is not None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A main contractor invitation is already pending",
            )
    membership = await session.scalar(
        select(ProjectMembership)
        .join(User, User.id == ProjectMembership.user_id)
        .where(
            ProjectMembership.project_id == project_id,
            User.email == str(data.email),
        ),
    )
    if membership is not None:
        raise HTTPException(
            status_code=409,
            detail="This user is already a project member",
        )

    invitation = await session.scalar(
        select(ProjectInvitation).where(
            ProjectInvitation.project_id == project_id,
            ProjectInvitation.email == str(data.email),
        ),
    )
    if invitation is not None and invitation.accepted_at is not None:
        raise HTTPException(
            status_code=409,
            detail="This invitation has already been accepted",
        )
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(UTC) + timedelta(days=7)
    if invitation is None:
        invitation = ProjectInvitation(
            project_id=project_id,
            email=str(data.email),
            role=data.role,
            token_hash=hash_invitation_token(token),
            invited_by_user_id=current_user.id,
            expires_at=expires_at,
        )
        session.add(invitation)
    else:
        invitation.role = data.role
        invitation.token_hash = hash_invitation_token(token)
        invitation.invited_by_user_id = current_user.id
        invitation.expires_at = expires_at
    await session.flush()
    invited_user = await session.scalar(
        select(User).where(User.email == invitation.email),
    )
    if invited_user is not None:
        project = await session.get(Project, project_id)
        notify_user(
            session,
            user_id=invited_user.id,
            tenant_id=invited_user.tenant_id,
            project_id=project_id,
            title="You have been invited to a project",
            message=f"{project.name if project else 'A project'} - {invitation.role.value.replace('_', ' ')}",
            action_url="/invitations/accept",
        )
    session.add(
        OutboxEvent(
            aggregate_type="project",
            aggregate_id=project_id,
            event_type="project.invitation.created",
            payload={
                "project_id": str(project_id),
                "invitation_id": str(invitation.id),
                "email": invitation.email,
                "role": invitation.role.value,
                "invited_by": str(current_user.id),
            },
        ),
    )
    await session.commit()
    await session.refresh(invitation)
    return ProjectInvitationCreated(
        **ProjectInvitationRead.model_validate(invitation).model_dump(),
        token=token,
    )


@router.get(
    "/api/projects/{project_id}/invitations",
    response_model=list[ProjectInvitationRead],
)
async def read_project_invitations(
    project_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ProjectInvitationRead]:
    await require_project_admin(project_id, current_user, session)
    invitations = await session.scalars(
        select(ProjectInvitation)
        .where(ProjectInvitation.project_id == project_id)
        .order_by(ProjectInvitation.created_at.desc()),
    )
    return [
        ProjectInvitationRead.model_validate(invitation)
        for invitation in invitations.all()
    ]


@router.delete(
    "/api/projects/{project_id}/invitations/{invitation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_project_invitation(
    project_id: UUID,
    invitation_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await require_project_admin(project_id, current_user, session)
    invitation = await session.scalar(
        select(ProjectInvitation).where(
            ProjectInvitation.id == invitation_id,
            ProjectInvitation.project_id == project_id,
            ProjectInvitation.accepted_at.is_(None),
        ),
    )
    if invitation is None:
        raise HTTPException(status_code=404, detail="Pending invitation not found")
    session.add(
        OutboxEvent(
            aggregate_type="project",
            aggregate_id=project_id,
            event_type="project.invitation.revoked",
            payload={
                "project_id": str(project_id),
                "invitation_id": str(invitation.id),
                "revoked_by": str(current_user.id),
            },
        ),
    )
    await session.delete(invitation)
    await session.commit()


@router.delete(
    "/api/projects/{project_id}/members/{member_user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_project_member(
    project_id: UUID,
    member_user_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await require_project_admin(project_id, current_user, session)
    if member_user_id == current_user.id:
        raise HTTPException(
            status_code=409,
            detail="The main contractor cannot remove their own project access",
        )
    membership = await session.scalar(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == member_user_id,
        ),
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Project member not found")
    if membership.role is ProjectRole.MAIN_CONTRACTOR:
        raise HTTPException(
            status_code=409,
            detail="The main contractor membership cannot be removed",
        )
    session.add(
        OutboxEvent(
            aggregate_type="project",
            aggregate_id=project_id,
            event_type="project.member.removed",
            payload={
                "project_id": str(project_id),
                "user_id": str(member_user_id),
                "role": membership.role.value,
                "removed_by": str(current_user.id),
            },
        ),
    )
    await session.delete(membership)
    await session.commit()


@router.get(
    "/api/project-invitations/{token}",
    response_model=InvitationDetails,
)
async def read_invitation(
    token: str,
    session: AsyncSession = Depends(get_db),
) -> InvitationDetails:
    invitation = await get_valid_invitation(session, token)
    project = await session.get(Project, invitation.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return InvitationDetails(
        email=invitation.email,
        role=invitation.role,
        project_name=project.name,
        project_reference=project.reference,
        expires_at=invitation.expires_at,
    )


@router.post(
    "/api/project-invitations/{token}/accept",
    response_model=ProjectMemberRead,
)
async def accept_invitation(
    token: str,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectMemberRead:
    invitation = await get_valid_invitation(session, token)
    membership = await accept_project_invitation(session, invitation, current_user)
    await session.flush()
    await session.refresh(membership)
    await session.commit()
    return ProjectMemberRead(
        user_id=current_user.id,
        email=current_user.email,
        tenant_id=current_user.tenant_id,
        role=membership.role,
        created_at=membership.created_at,
    )
