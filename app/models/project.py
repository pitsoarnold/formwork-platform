from datetime import datetime

from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, Index, Numeric, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import ProjectStatus, enum_column


class Project(UUIDPrimaryKey, Base):
    __tablename__ = "projects"
    __table_args__ = (
        Index("ix_projects_reference", "reference"),
        CheckConstraint(
            "original_contract_sum >= 0",
            name="ck_projects_original_contract_sum_nonnegative",
        ),
        CheckConstraint(
            "retention_percentage >= 0 AND retention_percentage <= 100",
            name="ck_projects_retention_percentage_range",
        ),
        CheckConstraint(
            "currency = upper(currency)",
            name="ck_projects_currency_uppercase",
        ),
    )

    name: Mapped[str] = mapped_column(String, nullable=False)
    reference: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(
        enum_column(ProjectStatus, "project_status"),
        nullable=False,
        default=ProjectStatus.DRAFT,
        server_default=ProjectStatus.DRAFT.value,
    )
    original_contract_sum: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )
    retention_percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0"),
        server_default=text("0"),
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="ZAR",
        server_default=text("'ZAR'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    memberships: Mapped[list["ProjectMembership"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    documents: Mapped[list["Document"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
    rfis: Mapped[list["RFI"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        foreign_keys="RFI.project_id",
        overlaps="document,rfis",
    )
    commercial_records: Mapped[list["CommercialRecord"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )


from app.models.project_membership import ProjectMembership
from app.models.document import Document
from app.models.rfi import RFI
from app.models.commercial_record import CommercialRecord
