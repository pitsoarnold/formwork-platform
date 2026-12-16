from enum import Enum

from sqlalchemy import Enum as SQLAlchemyEnum


class OrganizationRole(str, Enum):
    ORG_ADMIN = "org_admin"
    ORG_MEMBER = "org_member"


class PlatformRole(str, Enum):
    PLATFORM_ADMIN = "platform_admin"


class ProjectRole(str, Enum):
    MAIN_CONTRACTOR = "main_contractor"
    SUBCONTRACTOR = "subcontractor"
    CONSULTANT = "consultant"
    PRINCIPAL_AGENT = "principal_agent"
    QUANTITY_SURVEYOR = "quantity_surveyor"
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


class InstructionStatus(str, Enum):
    ISSUED = "issued"
    ACKNOWLEDGED = "acknowledged"
    CLOSED = "closed"


class VariationStatus(str, Enum):
    PROPOSED = "proposed"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    ASSESSED = "assessed"
    APPROVED = "approved"
    REJECTED = "rejected"
    CERTIFIED = "certified"


class PaymentApplicationStatus(str, Enum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    CERTIFIED = "certified"
    REJECTED = "rejected"


class PaymentCertificateStatus(str, Enum):
    ISSUED = "issued"
    PAID_TRACKED = "paid_tracked"
    DISPUTED = "disputed"


def enum_column(enum_class: type[Enum], name: str) -> SQLAlchemyEnum:
    return SQLAlchemyEnum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda members: [member.value for member in members],
    )
