import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginRequest, RegisterRequest


def test_registration_normalizes_email_and_tenant_name() -> None:
    request = RegisterRequest(
        tenant_name="  FormWork Partner  ",
        email="  Admin@Example.com ",
        password="a-secure-password",
    )

    assert request.tenant_name == "FormWork Partner"
    assert str(request.email) == "admin@example.com"


@pytest.mark.parametrize("schema", [RegisterRequest, LoginRequest])
def test_auth_schemas_reject_passwords_over_bcrypt_limit(schema) -> None:
    values = {
        "email": "admin@example.com",
        "password": "é" * 37,
    }
    if schema is RegisterRequest:
        values["tenant_name"] = "Example"

    with pytest.raises(ValidationError):
        schema(**values)
