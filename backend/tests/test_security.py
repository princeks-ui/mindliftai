
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_password_returns_hashed_value():
    password = "StrongPassword@123"

    password_hash = hash_password(password)

    assert password_hash != password
    assert isinstance(password_hash, str)
    assert len(password_hash) > 0


def test_verify_password_accepts_correct_password():
    password = "StrongPassword@123"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True


def test_verify_password_rejects_incorrect_password():
    password_hash = hash_password("StrongPassword@123")

    assert verify_password("WrongPassword@123", password_hash) is False


def test_create_access_token_contains_expected_claims():
    user_id = uuid4()
    role = "student"

    token = create_access_token(
        user_id=user_id,
        role=role,
    )

    payload = decode_access_token(token)

    assert payload["sub"] == str(user_id)
    assert payload["role"] == role
    assert payload["type"] == "access"
    assert "iat" in payload
    assert "exp" in payload
    assert payload["exp"] > payload["iat"]


def test_decode_access_token_rejects_invalid_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid.jwt.token")


def test_decode_access_token_rejects_missing_required_claim():
    payload = {
        "sub": str(uuid4()),
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)
