from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import VariationStatus, enum_column


class Variation(UUIDPrimaryKey, Base):
    __tablename__ = "variations"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "variation_number",
            name="uq_variations_project_number",
        ),
        UniqueConstraint("id", "project_id", name="uq_variations_id_project"),
        ForeignKeyConstraint(
            ["source_instruction_id", "project_id"],
            ["instructions.id", "instructions.project_id"],
            name="fk_variations_instruction_project",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["source_rfi_id", "project_id"],
            ["rfis.id", "rfis.project_id"],
            name="fk_variations_rfi_project",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["supporting_document_id", "project_id"],
            ["documents.id", "documents.project_id"],
            name="fk_variations_document_project",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["payment_certificate_id", "project_id"],
            ["payment_certificates.id", "payment_certificates.project_id"],
            name="fk_variations_certificate_project",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "claimed_amount >= 0",
            name="ck_variations_claimed_nonnegative",
        ),
        CheckConstraint(
            "assessed_amount IS NULL OR assessed_amount >= 0",
            name="ck_variations_assessed_nonnegative",
        ),
        CheckConstraint(
            "certified_amount IS NULL OR certified_amount >= 0",
            name="ck_variations_certified_nonnegative",
        ),
        Index("ix_variations_project_status", "project_id", "status"),
        Index("ix_variations_proposed_by", "proposed_by_user_id"),
        Index("ix_variations_submitted_by", "submitted_by_user_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    variation_number: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_instruction_id: Mapped[UUID | None] = mapped_column(nullable=True)
    source_rfi_id: Mapped[UUID | None] = mapped_column(nullable=True)
    proposed_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    submitted_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    status: Mapped[VariationStatus] = mapped_column(
        enum_column(VariationStatus, "variation_status"),
        nullable=False,
        default=VariationStatus.PROPOSED,
        server_default=VariationStatus.PROPOSED.value,
    )
    claimed_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    assessed_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )
    certified_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )
    qs_assessed_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    qs_assessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    approved_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    supporting_document_id: Mapped[UUID | None] = mapped_column(nullable=True)
    payment_certificate_id: Mapped[UUID | None] = mapped_column(
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

