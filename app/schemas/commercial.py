from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import (
    InstructionStatus,
    PaymentApplicationStatus,
    PaymentCertificateStatus,
    VariationStatus,
)
from app.schemas.projects import ReadModel


class InstructionCreate(BaseModel):
    reference_number: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=200)
    details: str = Field(min_length=1, max_length=10_000)
    linked_rfi_id: UUID | None = None
    supporting_document_id: UUID | None = None

    @field_validator("reference_number", "title", "details")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank")
        return value


class InstructionUpdate(BaseModel):
    status: InstructionStatus


class InstructionRead(ReadModel):
    id: UUID
    project_id: UUID
    reference_number: str
    title: str
    details: str
    issued_by_user_id: UUID
    issued_by_role: str
    issued_at: datetime
    status: InstructionStatus
    acknowledged_by_user_id: UUID | None
    acknowledged_at: datetime | None
    linked_rfi_id: UUID | None
    supporting_document_id: UUID | None


class VariationCreate(BaseModel):
    variation_number: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    claimed_amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    source_instruction_id: UUID | None = None
    source_rfi_id: UUID | None = None
    supporting_document_id: UUID | None = None

    @field_validator("variation_number", "title", "description")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank")
        return value

    @model_validator(mode="after")
    def require_a_source(self) -> "VariationCreate":
        if self.source_instruction_id is None and self.source_rfi_id is None:
            raise ValueError("Link the variation to an instruction or RFI")
        return self


class VariationTransition(BaseModel):
    status: VariationStatus
    assessed_amount: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )
    certified_amount: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )
    rejection_reason: str | None = Field(default=None, max_length=10_000)
    payment_certificate_id: UUID | None = None

    @field_validator("rejection_reason")
    @classmethod
    def strip_rejection_reason(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Rejection reason must not be blank")
        return value


class VariationRead(ReadModel):
    id: UUID
    project_id: UUID
    variation_number: str
    title: str
    description: str
    source_instruction_id: UUID | None
    source_rfi_id: UUID | None
    proposed_by_user_id: UUID
    submitted_by_user_id: UUID | None
    submitted_at: datetime | None
    status: VariationStatus
    claimed_amount: Decimal
    assessed_amount: Decimal | None
    certified_amount: Decimal | None
    qs_assessed_by_user_id: UUID | None
    qs_assessed_at: datetime | None
    approved_by_user_id: UUID | None
    approved_at: datetime | None
    rejection_reason: str | None
    supporting_document_id: UUID | None
    payment_certificate_id: UUID | None
    created_at: datetime


class PaymentApplicationCreate(BaseModel):
    application_number: str = Field(min_length=1, max_length=50)
    period_start: date
    period_end: date
    claimed_amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    notes: str | None = Field(default=None, max_length=10_000)

    @field_validator("application_number")
    @classmethod
    def strip_application_number(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Application number must not be blank")
        return value

    @model_validator(mode="after")
    def valid_period(self) -> "PaymentApplicationCreate":
        if self.period_start > self.period_end:
            raise ValueError("Period start must not be after period end")
        return self


class PaymentApplicationUpdate(BaseModel):
    status: PaymentApplicationStatus


class PaymentApplicationRead(ReadModel):
    id: UUID
    project_id: UUID
    application_number: str
    period_start: date
    period_end: date
    submitted_by_user_id: UUID
    submitted_at: datetime
    claimed_amount: Decimal
    status: PaymentApplicationStatus
    notes: str | None


class PaymentCertificateCreate(BaseModel):
    payment_application_id: UUID
    certificate_number: str = Field(min_length=1, max_length=50)
    certified_amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    retention_amount: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )

    @field_validator("certificate_number")
    @classmethod
    def strip_certificate_number(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Certificate number must not be blank")
        return value


class PaymentCertificateUpdate(BaseModel):
    status: PaymentCertificateStatus
    payment_status_reference: str | None = Field(default=None, max_length=150)

    @field_validator("payment_status_reference")
    @classmethod
    def strip_payment_reference(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Payment status reference must not be blank")
        return value

    @model_validator(mode="after")
    def paid_tracked_requires_reference(self) -> "PaymentCertificateUpdate":
        if self.status is PaymentCertificateStatus.PAID_TRACKED and not self.payment_status_reference:
            raise ValueError("A payment status reference is required")
        return self


class PaymentCertificateRead(ReadModel):
    id: UUID
    project_id: UUID
    payment_application_id: UUID
    certificate_number: str
    certified_amount: Decimal
    retention_amount: Decimal
    certified_by_user_id: UUID
    certified_at: datetime
    status: PaymentCertificateStatus
    payment_status_reference: str | None


class OutstandingVariation(BaseModel):
    id: UUID
    variation_number: str
    title: str
    status: VariationStatus
    claimed_amount: Decimal


class CommercialSummary(BaseModel):
    original_contract_sum: Decimal
    approved_variations: Decimal
    pending_variations: Decimal
    revised_contract_sum: Decimal
    certified_to_date: Decimal
    retention_held: Decimal
    outstanding_variations: list[OutstandingVariation]
    open_rfis_count: int
    pending_instructions_count: int
