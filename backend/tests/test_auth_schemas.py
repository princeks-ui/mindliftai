import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginRequest, RegisterRequest


def test_valid_registration_data():
    data = RegisterRequest(
    full_name="Test Student",
    email="student@example.com",
    password="SecurePass123!",
    consent_accepted=True,
    )

    assert data.full_name == "Test Student"
    assert data.email == "student@example.com"


def test_registration_rejects_short_name():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="A",
            email="student@example.com",
            password="SecurePass123!",
        )


def test_registration_rejects_invalid_email():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="Test Student",
            email="invalid-email",
            password="SecurePass123!",
        )


def test_registration_rejects_weak_password():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="Test Student",
            email="student@example.com",
            password="weakpassword",
        )


def test_registration_rejects_password_without_special_character():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="Test Student",
            email="student@example.com",
            password="SecurePass123",
        )


def test_login_rejects_invalid_email():
    with pytest.raises(ValidationError):
        LoginRequest(
            email="invalid-email",
            password="SecurePass123!",
        )


def test_login_accepts_valid_credentials_format():
    data = LoginRequest(
        email="student@example.com",
        password="SecurePass123!",
    )

    assert data.email == "student@example.com"
    assert data.password == "SecurePass123!"

def test_registration_rejects_name_without_alphabetic_characters():
    from pydantic import ValidationError
    from app.schemas.auth import RegisterRequest

    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="123456",
            email="test@example.com",
            password="StrongPass123!",
        )


def test_registration_rejects_password_without_lowercase():
    from pydantic import ValidationError
    from app.schemas.auth import RegisterRequest

    with pytest.raises(ValidationError, match="lowercase"):
        RegisterRequest(
            full_name="Prince Kumar",
            email="test@example.com",
            password="PASSWORD123!",
        )


def test_registration_rejects_password_without_number():
    from pydantic import ValidationError
    from app.schemas.auth import RegisterRequest

    with pytest.raises(ValidationError, match="number"):
        RegisterRequest(
            full_name="Prince Kumar",
            email="test@example.com",
            password="StrongPass!",
        )