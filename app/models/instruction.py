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
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import InstructionStatus, ProjectRole, enum_column


class Instruction(UUIDPrimaryKey, Base):
    __tablename__ = "instructions"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "reference_number",
            name="uq_instructions_project_reference",
        ),
        UniqueConstraint("id", "project_id", name="uq_instructions_id_project"),
        ForeignKeyConstraint(
            ["linked_rfi_id", "project_id"],
            ["rfis.id", "rfis.project_id"],
            name="fk_instructions_rfi_project",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["supporting_document_id", "project_id"],
            ["documents.id", "documents.project_id"],
            name="fk_instructions_document_project",
            ondelete="RESTRICT",
        ),
        Index("ix_instructions_project_status", "project_id", "status"),
        Index("ix_instructions_issued_by", "issued_by_user_id"),
        Index("ix_instructions_acknowledged_by", "acknowledged_by_user_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    reference_number: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    issued_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    issued_by_role: Mapped[ProjectRole] = mapped_column(
        enum_column(ProjectRole, "instruction_issued_by_role"),
        nullable=False,
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    status: Mapped[InstructionStatus] = mapped_column(
        enum_column(InstructionStatus, "instruction_status"),
        nullable=False,
        default=InstructionStatus.ISSUED,
        server_default=InstructionStatus.ISSUED.value,
    )
    acknowledged_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    linked_rfi_id: Mapped[UUID | None] = mapped_column(nullable=True)
    supporting_document_id: Mapped[UUID | None] = mapped_column(nullable=True)

