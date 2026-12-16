from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import RFIStatus, enum_column


class RFI(UUIDPrimaryKey, Base):
    __tablename__ = "rfis"
    __table_args__ = (
        UniqueConstraint("id", "project_id", name="uq_rfis_id_project"),
        ForeignKeyConstraint(
            ["document_id", "project_id"],
            ["documents.id", "documents.project_id"],
            name="fk_rfis_document_project",
            ondelete="CASCADE",
        ),
        Index("ix_rfis_project_id", "project_id"),
        Index("ix_rfis_document_project", "document_id", "project_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_id: Mapped[UUID] = mapped_column(nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[RFIStatus] = mapped_column(
        enum_column(RFIStatus, "rfi_status"),
        nullable=False,
        default=RFIStatus.OPEN,
        server_default=RFIStatus.OPEN.value,
    )
    response: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_to_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    responded_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    project: Mapped["Project"] = relationship(
        back_populates="rfis",
        foreign_keys=[project_id],
        overlaps="document,rfis",
    )
    document: Mapped["Document"] = relationship(
        back_populates="rfis",
        foreign_keys=[document_id],
        overlaps="project,rfis",
    )


from app.models.document import Document
from app.models.project import Project
