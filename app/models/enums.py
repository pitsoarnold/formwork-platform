from enum import Enum

from sqlalchemy import Enum as SQLAlchemyEnum


class OrganizationRole(str, Enum):
    ORG_ADMIN = "org_admin"
    ORG_MEMBER = "org_member"


class ProjectRole(str, Enum):
    MAIN_CONTRACTOR = "main_contractor"
    SUBCONTRACTOR = "subcontractor"
    CONSULTANT = "consultant"
    CLIENT = "client"


class ProjectStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class DocumentStatus(str, Enum):
    CURRENT = "current"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"


class RFIStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"


class CommercialStage(str, Enum):
    INSTRUCTION = "instruction"
    VARIATION = "variation"
    PAYMENT_APPLICATION = "payment_application"
    CERTIFICATE = "certificate"
    PAYMENT = "payment"


class CommercialStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    ISSUED = "issued"
    PAID = "paid"


def enum_column(enum_class: type[Enum], name: str) -> SQLAlchemyEnum:
    return SQLAlchemyEnum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda members: [member.value for member in members],
    )
