
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core.dependencies import get_current_user


@pytest.fixture
def fake_session():
    return AsyncMock()


@pytest.fixture
def active_user():
    return SimpleNamespace(
        id=uuid4(),
        email="student@example.com",
        is_active=True,
        role="student",
    )


def make_credentials(token="valid-token", scheme="Bearer"):
    return HTTPAuthorizationCredentials(
        scheme=scheme,
        credentials=token,
    )


def assert_unauthorized(exc_info):
    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Authentication required."
    assert exc_info.value.headers == {"WWW-Authenticate": "Bearer"}


@pytest.mark.asyncio
async def test_missing_credentials_returns_401(fake_session):
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=None,
            session=fake_session,
        )

    assert_unauthorized(exc_info)


@pytest.mark.asyncio
async def test_invalid_scheme_returns_401(fake_session):
    credentials = make_credentials(scheme="Basic")

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=credentials,
            session=fake_session,
        )

    assert_unauthorized(exc_info)


@pytest.mark.asyncio
async def test_invalid_jwt_returns_401(fake_session):
    credentials = make_credentials()

    with patch(
        "app.core.dependencies.decode_access_token",
        side_effect=jwt.InvalidTokenError("Invalid token"),
    ):
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=credentials,
                session=fake_session,
            )

    assert_unauthorized(exc_info)


@pytest.mark.asyncio
async def test_wrong_token_type_returns_401(fake_session):
    credentials = make_credentials()

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"type": "refresh", "sub": str(uuid4())},
    ):
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=credentials,
                session=fake_session,
            )

    assert_unauthorized(exc_info)


@pytest.mark.asyncio
async def test_missing_subject_returns_401(fake_session):
    credentials = make_credentials()

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"type": "access"},
    ):
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=credentials,
                session=fake_session,
            )

    assert_unauthorized(exc_info)


@pytest.mark.asyncio
@pytest.mark.parametrize("subject", ["not-a-uuid", None, 123])
async def test_invalid_subject_returns_401(fake_session, subject):
    credentials = make_credentials()

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"type": "access", "sub": subject},
    ):
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=credentials,
                session=fake_session,
            )

    assert_unauthorized(exc_info)


@pytest.mark.asyncio
async def test_nonexistent_user_returns_401(fake_session):
    credentials = make_credentials()
    user_id = uuid4()

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"type": "access", "sub": str(user_id)},
    ), patch(
        "app.core.dependencies.UserRepository.get_by_id",
        new_callable=AsyncMock,
        return_value=None,
    ) as get_by_id:

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=credentials,
                session=fake_session,
            )

    assert_unauthorized(exc_info)
    get_by_id.assert_awaited_once_with(fake_session, user_id)


@pytest.mark.asyncio
async def test_inactive_user_returns_403(fake_session):
    credentials = make_credentials()
    user_id = uuid4()

    inactive_user = SimpleNamespace(is_active=False)

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"type": "access", "sub": str(user_id)},
    ), patch(
        "app.core.dependencies.UserRepository.get_by_id",
        new_callable=AsyncMock,
        return_value=inactive_user,
    ):

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=credentials,
                session=fake_session,
            )

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "User account is inactive."


@pytest.mark.asyncio
async def test_active_user_is_returned(fake_session, active_user):
    credentials = make_credentials()
    user_id = active_user.id

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"type": "access", "sub": str(user_id)},
    ), patch(
        "app.core.dependencies.UserRepository.get_by_id",
        new_callable=AsyncMock,
        return_value=active_user,
    ) as get_by_id:

        result = await get_current_user(
            credentials=credentials,
            session=fake_session,
        )

    assert result is active_user
    get_by_id.assert_awaited_once_with(fake_session, user_id)


@pytest.mark.asyncio
async def test_lowercase_bearer_scheme_is_accepted(
    fake_session,
    active_user,
):
    credentials = make_credentials(scheme="bearer")

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={
            "type": "access",
            "sub": str(active_user.id),
        },
    ), patch(
        "app.core.dependencies.UserRepository.get_by_id",
        new_callable=AsyncMock,
        return_value=active_user,
    ):

        result = await get_current_user(
            credentials=credentials,
            session=fake_session,
        )

    assert result is active_user
