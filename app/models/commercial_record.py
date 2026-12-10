from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Date,
    DateTime,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import CommercialStage, CommercialStatus, enum_column


class CommercialRecord(UUIDPrimaryKey, Base):
    __tablename__ = "commercial_records"
    __table_args__ = (
        UniqueConstraint("id", "project_id", name="uq_commercial_records_id_project"),
        CheckConstraint(
            "amount IS NULL OR amount > 0",
            name="ck_commercial_records_positive_amount",
        ),
        CheckConstraint(
            "currency = upper(currency)",
            name="ck_commercial_records_uppercase_currency",
        ),
        ForeignKeyConstraint(
            ["predecessor_id", "project_id"],
            ["commercial_records.id", "commercial_records.project_id"],
            name="fk_commercial_records_predecessor_project",
            ondelete="RESTRICT",
        ),
        Index("ix_commercial_records_project_created", "project_id", "created_at"),
        Index("ix_commercial_records_predecessor_project", "predecessor_id", "project_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    stage: Mapped[CommercialStage] = mapped_column(
        enum_column(CommercialStage, "commercial_stage"),
        nullable=False,
    )
    status: Mapped[CommercialStatus] = mapped_column(
        enum_column(CommercialStatus, "commercial_status"),
        nullable=False,
        default=CommercialStatus.DRAFT,
        server_default=CommercialStatus.DRAFT.value,
    )
    predecessor_id: Mapped[UUID | None] = mapped_column(nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="ZAR",
        server_default=text("'ZAR'"),
    )
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    payment_reference: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    project: Mapped["Project"] = relationship(back_populates="commercial_records")
    predecessor: Mapped["CommercialRecord | None"] = relationship(
        remote_side="CommercialRecord.id",
        foreign_keys=[predecessor_id, project_id],
        overlaps="commercial_records,project",
    )


from app.models.project import Project
