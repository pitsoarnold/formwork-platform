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
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import PaymentCertificateStatus, enum_column


class PaymentCertificate(UUIDPrimaryKey, Base):
    __tablename__ = "payment_certificates"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "certificate_number",
            name="uq_payment_certificates_project_number",
        ),
        UniqueConstraint(
            "payment_application_id",
            name="uq_payment_certificates_application",
        ),
        UniqueConstraint("id", "project_id", name="uq_payment_certificates_id_project"),
        ForeignKeyConstraint(
            ["payment_application_id", "project_id"],
            ["payment_applications.id", "payment_applications.project_id"],
            name="fk_payment_certificates_application_project",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "certified_amount >= 0",
            name="ck_payment_certificates_certified_nonnegative",
        ),
        CheckConstraint(
            "retention_amount >= 0 AND retention_amount <= certified_amount",
            name="ck_payment_certificates_retention_range",
        ),
        Index("ix_payment_certificates_project_status", "project_id", "status"),
        Index("ix_payment_certificates_certified_by", "certified_by_user_id"),
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    payment_application_id: Mapped[UUID] = mapped_column(nullable=False)
    certificate_number: Mapped[str] = mapped_column(String(50), nullable=False)
    certified_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    retention_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    certified_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    certified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    status: Mapped[PaymentCertificateStatus] = mapped_column(
        enum_column(PaymentCertificateStatus, "payment_certificate_status"),
        nullable=False,
        default=PaymentCertificateStatus.ISSUED,
        server_default=PaymentCertificateStatus.ISSUED.value,
    )
    payment_status_reference: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

