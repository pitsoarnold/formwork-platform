from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.security import verify_password
from app.models.document import Document
from app.models.document_revision import DocumentRevision
from app.models.enums import ProjectRole
from app.models.outbox_event import OutboxEvent
from app.models.project import Project
from app.models.project_membership import ProjectMembership
from app.models.rfi import RFI
from app.models.tenant import Tenant
from app.models.user import User
from scripts.seed_data import PROJECT_REFERENCE, seed_data


async def test_seed_data_is_complete_and_idempotent(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await seed_data(session_factory)
    async with session_factory() as session:
        initial_event_count = await session.scalar(
            select(func.count()).select_from(OutboxEvent),
        )

    await seed_data(session_factory)

    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(Tenant)) == 4
        assert await session.scalar(select(func.count()).select_from(User)) == 5
        assert await session.scalar(select(func.count()).select_from(Project)) == 1
        assert (
            await session.scalar(
                select(func.count()).select_from(ProjectMembership),
            )
            == 5
        )
        assert (
            await session.scalar(select(func.count()).select_from(Document)) == 3
        )
        assert (
            await session.scalar(
                select(func.count()).select_from(DocumentRevision),
            )
            == 4
        )
        assert await session.scalar(select(func.count()).select_from(RFI)) == 2

        project = await session.scalar(
            select(Project).where(Project.reference == PROJECT_REFERENCE),
        )
        assert project is not None
        memberships = (
            await session.scalars(
                select(ProjectMembership).where(
                    ProjectMembership.project_id == project.id,
                ),
            )
        ).all()
        assert {membership.role for membership in memberships} == {
            ProjectRole.MAIN_CONTRACTOR,
            ProjectRole.SUBCONTRACTOR,
            ProjectRole.CONSULTANT,
        }
        role_by_email = dict(
            (
                await session.execute(
                    select(User.email, ProjectMembership.role)
                    .join(ProjectMembership, ProjectMembership.user_id == User.id)
                    .where(ProjectMembership.project_id == project.id),
                )
            ).all(),
        )
        assert role_by_email == {
            "admin@thababosiu.co.ls": ProjectRole.MAIN_CONTRACTOR,
            "agent@thababosiu.co.ls": ProjectRole.MAIN_CONTRACTOR,
            "foreman@maseruelectrical.co.ls": ProjectRole.SUBCONTRACTOR,
            "qs@mokoena.co.ls": ProjectRole.CONSULTANT,
            "architect@pioneer.co.ls": ProjectRole.CONSULTANT,
        }

        admin = await session.scalar(
            select(User).where(User.email == "admin@thababosiu.co.ls"),
        )
        assert admin is not None
        assert verify_password("password123", admin.password_hash)
        assert (
            await session.scalar(select(func.count()).select_from(OutboxEvent))
            == initial_event_count
        )
