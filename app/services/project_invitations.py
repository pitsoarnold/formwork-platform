import hashlib
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ProjectRole
from app.models.outbox_event import OutboxEvent
from app.models.notification import Notification
from app.models.project_invitation import ProjectInvitation
from app.models.project_membership import ProjectMembership
from app.models.user import User


def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def get_valid_invitation(
    session: AsyncSession,
    token: str,
) -> ProjectInvitation:
    invitation = await session.scalar(
        select(ProjectInvitation)
        .where(ProjectInvitation.token_hash == hash_invitation_token(token))
        .with_for_update(),
    )
    if invitation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found",
        )
    if invitation.accepted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="This invitation has already been accepted",
        )
    expires_at = invitation.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= datetime.now(UTC):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="This invitation has expired",
        )
    return invitation


async def accept_project_invitation(
    session: AsyncSession,
    invitation: ProjectInvitation,
    user: User,
) -> ProjectMembership:
    if invitation.email.lower() != user.email.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sign in with the email address this invitation was sent to",
        )
    existing_membership = await session.scalar(
        select(ProjectMembership).where(
            ProjectMembership.project_id == invitation.project_id,
            ProjectMembership.user_id == user.id,
        ),
    )
    if existing_membership is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are already a member of this project",
        )

    membership = ProjectMembership(
        project_id=invitation.project_id,
        tenant_id=user.tenant_id,
        user_id=user.id,
        role=ProjectRole(invitation.role),
    )
    invitation.accepted_at = datetime.now(UTC)
    session.add_all(
        [
            membership,
            OutboxEvent(
                aggregate_type="project",
                aggregate_id=invitation.project_id,
                event_type="project.invitation.accepted",
                payload={
                    "project_id": str(invitation.project_id),
                    "invitation_id": str(invitation.id),
                    "user_id": str(user.id),
                    "tenant_id": str(user.tenant_id),
                    "role": invitation.role.value,
                },
            ),
            Notification(
                user_id=user.id,
                tenant_id=user.tenant_id,
                project_id=invitation.project_id,
                title="Project invitation accepted",
                message=f"You joined this project as {invitation.role.value.replace('_', ' ')}.",
                action_url=f"/projects/{invitation.project_id}",
            ),
        ],
    )
    return membership


def ensure_main_contractor_role(role: ProjectRole) -> None:
    if role is ProjectRole.MAIN_CONTRACTOR:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invitations cannot assign the main contractor role",
        )


