from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import ProjectRole, enum_column


class ProjectMembership(UUIDPrimaryKey, Base):
    __tablename__ = "project_memberships"
    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "tenant_id"],
            ["users.id", "users.tenant_id"],
            name="fk_project_memberships_user_tenant",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "project_id",
            "user_id",
            name="uq_project_memberships_project_user",
        ),
        Index("ix_project_memberships_project_id", "project_id"),
        Index("ix_project_memberships_tenant_id", "tenant_id"),
        Index(
            "ix_project_memberships_user_tenant",
            "user_id",
            "tenant_id",
        ),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    tenant_id: Mapped[UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(nullable=False)
    role: Mapped[ProjectRole] = mapped_column(
        enum_column(ProjectRole, "project_role"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    project: Mapped["Project"] = relationship(back_populates="memberships")
    tenant: Mapped["Tenant"] = relationship(
        back_populates="project_memberships",
        overlaps="user,project_memberships",
    )
    user: Mapped["User"] = relationship(
        back_populates="project_memberships",
        foreign_keys="ProjectMembership.user_id",
    )


from app.models.project import Project
from app.models.tenant import Tenant
from app.models.user import User
