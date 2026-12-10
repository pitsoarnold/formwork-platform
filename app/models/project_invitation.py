from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import ProjectRole, enum_column


class ProjectInvitation(UUIDPrimaryKey, Base):
    __tablename__ = "project_invitations"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "email",
            name="uq_project_invitations_project_email",
        ),
        Index("ix_project_invitations_project_id", "project_id"),
        Index("ix_project_invitations_token_hash", "token_hash", unique=True),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[ProjectRole] = mapped_column(
        enum_column(ProjectRole, "invitation_project_role"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    invited_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
