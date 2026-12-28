from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)
from decimal import Decimal

from app.models.enums import (
    CommercialStage,
    CommercialStatus,
    DocumentStatus,
    ProjectRole,
    ProjectStatus,
    RFIStatus,
)


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    reference: str = Field(min_length=1, max_length=100)
    creator_role: ProjectRole = ProjectRole.MAIN_CONTRACTOR
    original_contract_sum: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)
    retention_percentage: Decimal = Field(default=Decimal("0"), ge=0, le=100, max_digits=5, decimal_places=2)
    currency: str = Field(default="ZAR", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")

    @field_validator("name", "reference")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank")
        return value

    @field_validator("creator_role")
    @classmethod
    def validate_creator_role(cls, value: ProjectRole) -> ProjectRole:
        if value not in {
            ProjectRole.MAIN_CONTRACTOR,
            ProjectRole.CLIENT,
            ProjectRole.PRINCIPAL_AGENT,
        }:
            raise ValueError(
                "Project creator must be main_contractor, client, or principal_agent",
            )
        return value


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    reference: str | None = Field(default=None, min_length=1, max_length=100)
    status: ProjectStatus | None = None
    original_contract_sum: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )
    retention_percentage: Decimal | None = Field(
        default=None,
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
    )
    currency: str | None = Field(
        default=None,
        min_length=3,
        max_length=3,
        pattern=r"^[A-Z]{3}$",
    )

    @field_validator("name", "reference")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("This field must not be blank")
        return value


class ProjectRead(ReadModel):
    id: UUID
    name: str
    reference: str
    status: ProjectStatus
    created_at: datetime
    role: ProjectRole | None = None
    original_contract_sum: Decimal = Decimal("0")
    retention_percentage: Decimal = Decimal("0")
    currency: str = "ZAR"


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    file_url: HttpUrl

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title must not be blank")
        return value


class DocumentRevisionRead(ReadModel):
    id: UUID
    document_id: UUID
    revision: int
    title: str
    file_url: str
    created_by_user_id: UUID | None
    created_at: datetime


class DocumentRevisionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    file_url: HttpUrl

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title must not be blank")
        return value


class DocumentRead(ReadModel):
    id: UUID
    project_id: UUID
    originating_tenant_id: UUID | None
    originating_tenant_name: str | None = None
    title: str
    file_url: str
    revision: int
    status: DocumentStatus
    created_at: datetime
    revision_history: list[DocumentRevisionRead] = Field(default_factory=list)


class RFICreate(BaseModel):
    document_id: UUID
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)

    @field_validator("title", "description")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank")
        return value


class RFIRead(ReadModel):
    id: UUID
    project_id: UUID
    document_id: UUID
    title: str
    description: str
    status: RFIStatus
    response: str | None
    assigned_to_user_id: UUID | None
    responded_by_user_id: UUID | None
    responded_at: datetime | None
    closed_at: datetime | None
    created_at: datetime


class RFIUpdate(BaseModel):
    response: str | None = Field(default=None, min_length=1, max_length=10_000)
    status: RFIStatus | None = None
    assigned_to_user_id: UUID | None = None

    @field_validator("response")
    @classmethod
    def response_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Response must not be blank")
        return value


class ProjectMemberRead(ReadModel):
    user_id: UUID
    email: EmailStr
    tenant_id: UUID
    role: ProjectRole
    created_at: datetime


class ProjectInvitationCreate(BaseModel):
    email: EmailStr
    role: ProjectRole

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class ProjectInvitationRead(ReadModel):
    id: UUID
    project_id: UUID
    email: EmailStr
    role: ProjectRole
    expires_at: datetime
    accepted_at: datetime | None
    created_at: datetime


class InvitationDetails(BaseModel):
    email: EmailStr
    role: ProjectRole
    project_name: str
    project_reference: str
    expires_at: datetime


class ProjectInvitationCreated(ProjectInvitationRead):
    token: str


class CommercialRecordCreate(BaseModel):
    stage: CommercialStage
    predecessor_id: UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="ZAR", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    due_date: date | None = None

    @field_validator("title", "description")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank")
        return value

    @model_validator(mode="after")
    def monetary_records_require_amount(self) -> "CommercialRecordCreate":
        if self.stage is not CommercialStage.INSTRUCTION and self.amount is None:
            raise ValueError("An amount is required for this commercial record")
        return self


class CommercialRecordUpdate(BaseModel):
    status: CommercialStatus
    payment_reference: str | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("payment_reference")
    @classmethod
    def payment_reference_must_not_be_blank(
        cls,
        value: str | None,
    ) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Payment reference must not be blank")
        return value

    @model_validator(mode="after")
    def paid_records_require_reference(self) -> "CommercialRecordUpdate":
        if self.status is CommercialStatus.PAID and not self.payment_reference:
            raise ValueError("A payment reference is required when recording payment")
        return self


class CommercialRecordRead(ReadModel):
    id: UUID
    project_id: UUID
    stage: CommercialStage
    status: CommercialStatus
    predecessor_id: UUID | None
    title: str
    description: str
    amount: Decimal | None
    currency: str
    due_date: date | None
    payment_reference: str | None
    paid_at: datetime | None
    created_by_user_id: UUID | None
    created_at: datetime
    updated_at: datetime


class ProjectDetail(ProjectRead):
    documents: list[DocumentRead]
    rfis: list[RFIRead]
    commercial_records: list[CommercialRecordRead]
