from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import OrganizationRole, PlatformRole, enum_column


class User(UUIDPrimaryKey, Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("id", "tenant_id", name="uq_users_id_tenant_id"),
        Index("uq_users_email_lower", func.lower(text("email")), unique=True),
        Index("ix_users_tenant_id", "tenant_id"),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    role: Mapped[OrganizationRole] = mapped_column(
        enum_column(OrganizationRole, "organization_role"),
        nullable=False,
    )
    platform_role: Mapped[PlatformRole | None] = mapped_column(
        enum_column(PlatformRole, "platform_role"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    tenant: Mapped["Tenant"] = relationship(back_populates="users")
    project_memberships: Mapped[list["ProjectMembership"]] = relationship(
        back_populates="user",
        foreign_keys="ProjectMembership.user_id",
    )


from app.models.project_membership import ProjectMembership
from app.models.tenant import Tenant
