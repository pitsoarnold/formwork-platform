from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import DocumentStatus, enum_column


class Document(UUIDPrimaryKey, Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("id", "project_id", name="uq_documents_id_project"),
        Index("ix_documents_project_id", "project_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    originating_tenant_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("tenants.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    file_url: Mapped[str] = mapped_column(String, nullable=False)
    revision: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    status: Mapped[DocumentStatus] = mapped_column(
        enum_column(DocumentStatus, "document_status"),
        nullable=False,
        default=DocumentStatus.CURRENT,
        server_default=DocumentStatus.CURRENT.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    project: Mapped["Project"] = relationship(back_populates="documents")
    rfis: Mapped[list["RFI"]] = relationship(
        back_populates="document",
        foreign_keys="RFI.document_id",
        overlaps="project,rfis",
    )
    revision_history: Mapped[list["DocumentRevision"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentRevision.revision",
    )
    originating_tenant: Mapped["Tenant | None"] = relationship(
        foreign_keys=[originating_tenant_id],
    )

    @property
    def originating_tenant_name(self) -> str | None:
        return (
            self.originating_tenant.name
            if self.originating_tenant is not None
            else None
        )


from app.models.document_revision import DocumentRevision
from app.models.project import Project
from app.models.rfi import RFI
from app.models.tenant import Tenant
