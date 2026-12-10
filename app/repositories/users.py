from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


async def get_user_by_email(
    session: AsyncSession,
    email: str,
) -> User | None:
    return await session.scalar(
        select(User).where(func.lower(User.email) == email.lower()),
    )


async def get_user_by_id(
    session: AsyncSession,
    user_id: UUID,
) -> User | None:
    return await session.scalar(select(User).where(User.id == user_id))
