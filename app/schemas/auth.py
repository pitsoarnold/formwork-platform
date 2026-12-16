from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import OrganizationRole, PlatformRole


class RegisterRequest(BaseModel):
    tenant_name: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=8)
    invitation_token: str | None = Field(default=None, min_length=16, max_length=200)

    @field_validator("tenant_name")
    @classmethod
    def tenant_name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Tenant name must not be blank")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("password")
    @classmethod
    def password_must_fit_bcrypt_limit(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be no more than 72 bytes")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("password")
    @classmethod
    def password_must_fit_bcrypt_limit(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be no more than 72 bytes")
        return value


class UserRead(BaseModel):
    id: UUID
    tenant_id: UUID
    email: EmailStr
    role: OrganizationRole
    platform_role: PlatformRole | None = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead
