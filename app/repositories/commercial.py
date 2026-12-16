from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ProjectRole
from app.models.instruction import Instruction
from app.models.payment_application import PaymentApplication
from app.models.payment_certificate import PaymentCertificate
from app.models.project_membership import ProjectMembership
from app.models.user import User
from app.models.variation import Variation


async def list_instructions(
    session: AsyncSession,
    project_id: UUID,
) -> list[Instruction]:
    result = await session.scalars(
        select(Instruction)
        .where(Instruction.project_id == project_id)
        .order_by(Instruction.issued_at.desc(), Instruction.id),
    )
    return list(result.all())


async def list_variations(
    session: AsyncSession,
    project_id: UUID,
    user: User,
    role: ProjectRole,
) -> list[Variation]:
    query = select(Variation).where(Variation.project_id == project_id)
    if role is ProjectRole.SUBCONTRACTOR:
        query = query.where(
            (Variation.proposed_by_user_id == user.id)
            | (Variation.submitted_by_user_id == user.id),
        )
    result = await session.scalars(
        query.order_by(Variation.created_at.desc(), Variation.variation_number),
    )
    return list(result.all())


async def list_payment_applications(
    session: AsyncSession,
    project_id: UUID,
    user: User,
    role: ProjectRole,
) -> list[PaymentApplication]:
    query = select(PaymentApplication).where(
        PaymentApplication.project_id == project_id,
    )
    if role is ProjectRole.SUBCONTRACTOR:
        query = query.where(
            PaymentApplication.submitted_by_user_id == user.id,
        )
    result = await session.scalars(
        query.order_by(
            PaymentApplication.submitted_at.desc(),
            PaymentApplication.application_number,
        ),
    )
    return list(result.all())


async def list_payment_certificates(
    session: AsyncSession,
    project_id: UUID,
    user: User,
    role: ProjectRole,
) -> list[PaymentCertificate]:
    query = (
        select(PaymentCertificate)
        .join(
            PaymentApplication,
            PaymentApplication.id == PaymentCertificate.payment_application_id,
        )
        .where(PaymentCertificate.project_id == project_id)
    )
    if role is ProjectRole.SUBCONTRACTOR:
        query = query.where(PaymentApplication.submitted_by_user_id == user.id)
    result = await session.scalars(
        query.order_by(
            PaymentCertificate.certified_at.desc(),
            PaymentCertificate.certificate_number,
        ),
    )
    return list(result.all())


async def get_project_member(
    session: AsyncSession,
    project_id: UUID,
    user_id: UUID,
) -> ProjectMembership | None:
    return await session.scalar(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user_id,
        ),
    )

