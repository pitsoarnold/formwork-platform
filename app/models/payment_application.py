from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import PaymentApplicationStatus, enum_column


class PaymentApplication(UUIDPrimaryKey, Base):
    __tablename__ = "payment_applications"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "application_number",
            name="uq_payment_applications_project_number",
        ),
        UniqueConstraint(
            "id",
            "project_id",
            name="uq_payment_applications_id_project",
        ),
        CheckConstraint(
            "period_start <= period_end",
            name="ck_payment_applications_valid_period",
        ),
        CheckConstraint(
            "claimed_amount >= 0",
            name="ck_payment_applications_claimed_nonnegative",
        ),
        Index("ix_payment_applications_project_status", "project_id", "status"),
        Index("ix_payment_applications_submitted_by", "submitted_by_user_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    application_number: Mapped[str] = mapped_column(String(50), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    submitted_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    claimed_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[PaymentApplicationStatus] = mapped_column(
        enum_column(PaymentApplicationStatus, "payment_application_status"),
        nullable=False,
        default=PaymentApplicationStatus.SUBMITTED,
        server_default=PaymentApplicationStatus.SUBMITTED.value,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

