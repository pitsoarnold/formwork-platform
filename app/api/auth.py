from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.core.config import get_settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.enums import OrganizationRole
from app.models.outbox_event import OutboxEvent
from app.models.tenant import Tenant
from app.models.user import User
from app.repositories.users import get_user_by_email
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    UserRead,
)
from app.services.project_invitations import (
    accept_project_invitation,
    get_valid_invitation,
)

router = APIRouter(prefix="/api/auth", tags=["authentication"])


def build_auth_response(user: User) -> AuthResponse:
    settings = get_settings()
    return AuthResponse(
        access_token=create_access_token(user.id),
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=UserRead.model_validate(user, from_attributes=True),
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
    session: AsyncSession = Depends(get_db),
) -> AuthResponse:
    invitation = (
        await get_valid_invitation(session, data.invitation_token)
        if data.invitation_token
        else None
    )
    if invitation is not None and invitation.email.lower() != str(data.email).lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Use the invited email address to create this account",
        )
    existing_user = await get_user_by_email(session, str(data.email))
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    tenant = Tenant(name=data.tenant_name)
    user = User(
        tenant=tenant,
        email=str(data.email),
        password_hash=get_password_hash(data.password),
        role=OrganizationRole.ORG_ADMIN,
    )
    session.add_all(
        [
            tenant,
            user,
        ],
    )
    try:
        await session.flush()
        if invitation is not None:
            await accept_project_invitation(session, invitation, user)
        session.add_all(
            [
                OutboxEvent(
                    aggregate_type="tenant",
                    aggregate_id=tenant.id,
                    event_type="tenant.created",
                    payload={"tenant_id": str(tenant.id), "name": tenant.name},
                ),
                OutboxEvent(
                    aggregate_type="user",
                    aggregate_id=user.id,
                    event_type="user.registered",
                    payload={
                        "user_id": str(user.id),
                        "tenant_id": str(tenant.id),
                        "email": user.email,
                    },
                ),
            ],
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing_user = await get_user_by_email(session, str(data.email))
        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            ) from None
        raise

    await session.refresh(user)
    return build_auth_response(user)


@router.post("/login", response_model=AuthResponse)
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_db),
) -> AuthResponse:
    user = await get_user_by_email(session, str(data.email))
    if (
        user is None
        or not user.is_active
        or not verify_password(data.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return build_auth_response(user)


@router.get("/me", response_model=UserRead)
async def read_current_user(
    current_user: User = Depends(get_current_user),
) -> UserRead:
    return UserRead.model_validate(current_user, from_attributes=True)
