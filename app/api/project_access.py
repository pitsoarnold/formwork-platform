from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ProjectRole
from app.models.project_membership import ProjectMembership
from app.models.user import User
from app.repositories.projects import get_project_membership


async def require_project_membership(
    project_id: UUID,
    user: User,
    session: AsyncSession,
) -> ProjectMembership:
    membership = await get_project_membership(session, project_id, user)
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return membership


async def require_main_contractor(
    project_id: UUID,
    user: User,
    session: AsyncSession,
) -> ProjectMembership:
    membership = await require_project_membership(project_id, user, session)
    if membership.role is not ProjectRole.MAIN_CONTRACTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the main contractor can manage project access",
        )
    return membership


async def require_project_admin(
    project_id: UUID,
    user: User,
    session: AsyncSession,
) -> ProjectMembership:
    membership = await require_project_membership(project_id, user, session)
    if membership.role not in {ProjectRole.MAIN_CONTRACTOR, ProjectRole.CLIENT}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the main contractor or client can manage this project",
        )
    return membership
