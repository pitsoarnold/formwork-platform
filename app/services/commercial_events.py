from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ProjectRole
from app.models.notification import Notification
from app.models.outbox_event import OutboxEvent
from app.models.project_membership import ProjectMembership
from app.models.user import User


def emit_commercial_event(
    session: AsyncSession,
    *,
    project_id: UUID,
    aggregate_type: str,
    aggregate_id: UUID,
    event_type: str,
    actor: User,
    actor_role: ProjectRole,
    payload: dict[str, Any],
) -> None:
    session.add(
        OutboxEvent(
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            actor_user_id=actor.id,
            actor_role=actor_role.value,
            tenant_id=actor.tenant_id,
            occurred_at=datetime.now(UTC),
            payload={"project_id": str(project_id), **payload},
        ),
    )


def notify_user(
    session: AsyncSession,
    *,
    user_id: UUID,
    tenant_id: UUID,
    project_id: UUID,
    title: str,
    message: str,
    action_url: str,
) -> None:
    session.add(
        Notification(
            user_id=user_id,
            tenant_id=tenant_id,
            project_id=project_id,
            title=title,
            message=message,
            action_url=action_url,
            is_read=False,
        ),
    )


async def notify_project_roles(
    session: AsyncSession,
    *,
    project_id: UUID,
    roles: set[ProjectRole],
    actor_user_id: UUID | None,
    title: str,
    message: str,
    action_url: str,
) -> None:
    if not roles:
        return
    result = await session.execute(
        select(ProjectMembership.user_id, ProjectMembership.tenant_id).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.role.in_(roles),
            ProjectMembership.user_id != actor_user_id
            if actor_user_id is not None
            else True,
        ),
    )
    for user_id, tenant_id in result.all():
        notify_user(
            session,
            user_id=user_id,
            tenant_id=tenant_id,
            project_id=project_id,
            title=title,
            message=message,
            action_url=action_url,
        )
