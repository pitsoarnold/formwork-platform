from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document import Document
from app.models.commercial_record import CommercialRecord
from app.models.enums import ProjectRole
from app.models.project import Project
from app.models.project_membership import ProjectMembership
from app.models.rfi import RFI
from app.models.user import User


async def get_project_membership(
    session: AsyncSession,
    project_id: UUID,
    user: User,
) -> ProjectMembership | None:
    return await session.scalar(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.id,
            ProjectMembership.tenant_id == user.tenant_id,
        ),
    )


async def list_user_projects(
    session: AsyncSession,
    user: User,
) -> list[tuple[Project, ProjectRole]]:
    result = await session.execute(
        select(Project, ProjectMembership.role)
        .join(ProjectMembership, ProjectMembership.project_id == Project.id)
        .where(
            ProjectMembership.user_id == user.id,
            ProjectMembership.tenant_id == user.tenant_id,
        )
        .order_by(Project.created_at.desc(), Project.id),
    )
    return list(result.all())


async def get_project(
    session: AsyncSession,
    project_id: UUID,
) -> Project | None:
    return await session.get(Project, project_id)


async def list_project_documents(
    session: AsyncSession,
    project_id: UUID,
) -> list[Document]:
    result = await session.scalars(
        select(Document)
        .options(
            selectinload(Document.revision_history),
            selectinload(Document.originating_tenant),
        )
        .where(Document.project_id == project_id)
        .order_by(Document.created_at.desc(), Document.id),
    )
    return list(result.all())


async def list_project_rfis(
    session: AsyncSession,
    project_id: UUID,
) -> list[RFI]:
    result = await session.scalars(
        select(RFI)
        .where(RFI.project_id == project_id)
        .order_by(RFI.created_at.desc(), RFI.id),
    )
    return list(result.all())


async def list_project_commercial_records(
    session: AsyncSession,
    project_id: UUID,
) -> list[CommercialRecord]:
    result = await session.scalars(
        select(CommercialRecord)
        .where(CommercialRecord.project_id == project_id)
        .order_by(CommercialRecord.created_at, CommercialRecord.id),
    )
    return list(result.all())
