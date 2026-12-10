from jose import jwt

from app.core.config import get_settings
from app.core.security import (
    ALGORITHM,
    create_access_token,
    get_password_hash,
    verify_password,
)


def test_password_hash_verification() -> None:
    password = "a-secure-password"
    password_hash = get_password_hash(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_access_token_contains_subject_and_expiration(
    monkeypatch,
) -> None:
    secret = "local-test-secret-that-is-at-least-32-chars"
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://formwork:formwork@localhost:5432/formwork_db",
    )
    monkeypatch.setenv("JWT_SECRET", secret)
    get_settings.cache_clear()
    try:
        token = create_access_token("user-123")
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM])
        assert payload["sub"] == "user-123"
        assert payload["exp"] > 0
    finally:
        get_settings.cache_clear()
