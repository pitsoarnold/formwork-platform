from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey


class Tenant(UUIDPrimaryKey, Base):
    __tablename__ = "tenants"

    name: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    users: Mapped[list["User"]] = relationship(back_populates="tenant")
    project_memberships: Mapped[list["ProjectMembership"]] = relationship(
        back_populates="tenant",
        overlaps="user",
    )


from app.models.project_membership import ProjectMembership
from app.models.user import User
