from datetime import datetime

from sqlalchemy import DateTime, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKey
from app.models.enums import ProjectStatus, enum_column


class Project(UUIDPrimaryKey, Base):
    __tablename__ = "projects"
    __table_args__ = (Index("ix_projects_reference", "reference"),)

    name: Mapped[str] = mapped_column(String, nullable=False)
    reference: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(
        enum_column(ProjectStatus, "project_status"),
        nullable=False,
        default=ProjectStatus.DRAFT,
        server_default=ProjectStatus.DRAFT.value,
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
