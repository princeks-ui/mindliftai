
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.models.user import User
from app.repositories.user_repository import UserRepository


@pytest.fixture
def fake_session():
    """Provide a mocked async database session."""
    session = AsyncMock()
    session.add = Mock()
    return session


@pytest.fixture
def fake_user():
    """Create a sample user object."""
    return User(
        email="student@example.com",
        password_hash="hashed-password",
    )


@pytest.mark.asyncio
async def test_get_by_id_returns_user(fake_session, fake_user):
    """Should return a user when the ID exists."""

    result = Mock()
    result.scalar_one_or_none.return_value = fake_user
    fake_session.execute.return_value = result

    user_id = uuid4()

    user = await UserRepository.get_by_id(
        fake_session,
        user_id,
    )

    assert user is fake_user
    fake_session.execute.assert_awaited_once()
    result.scalar_one_or_none.assert_called_once()


@pytest.mark.asyncio
async def test_get_by_id_returns_none_when_user_not_found(fake_session):
    """Should return None when the user ID does not exist."""

    result = Mock()
    result.scalar_one_or_none.return_value = None
    fake_session.execute.return_value = result

    user = await UserRepository.get_by_id(
        fake_session,
        uuid4(),
    )

    assert user is None
    fake_session.execute.assert_awaited_once()
    result.scalar_one_or_none.assert_called_once()


@pytest.mark.asyncio
async def test_get_by_email_returns_user(fake_session, fake_user):
    """Should return a user when the email exists."""

    result = Mock()
    result.scalar_one_or_none.return_value = fake_user
    fake_session.execute.return_value = result

    user = await UserRepository.get_by_email(
        fake_session,
        "student@example.com",
    )

    assert user is fake_user
    fake_session.execute.assert_awaited_once()
    result.scalar_one_or_none.assert_called_once()


@pytest.mark.asyncio
async def test_get_by_email_returns_none_when_not_found(fake_session):
    """Should return None when the email does not exist."""

    result = Mock()
    result.scalar_one_or_none.return_value = None
    fake_session.execute.return_value = result

    user = await UserRepository.get_by_email(
        fake_session,
        "unknown@example.com",
    )

    assert user is None
    fake_session.execute.assert_awaited_once()
    result.scalar_one_or_none.assert_called_once()


@pytest.mark.asyncio
async def test_create_user_success(fake_session):
    """Should create, flush and refresh a new user."""

    user = await UserRepository.create(
        fake_session,
        email="student@example.com",
        password_hash="hashed-password",
    )

    assert isinstance(user, User)
    assert user.email == "student@example.com"
    assert user.password_hash == "hashed-password"

    fake_session.add.assert_called_once_with(user)
    fake_session.flush.assert_awaited_once()
    fake_session.refresh.assert_awaited_once_with(user)


@pytest.mark.asyncio
async def test_create_user_propagates_flush_error(fake_session):
    """Should propagate database errors during flush."""

    fake_session.flush.side_effect = RuntimeError(
        "Database flush failed"
    )

    with pytest.raises(
        RuntimeError,
        match="Database flush failed",
    ):
        await UserRepository.create(
            fake_session,
            email="student@example.com",
            password_hash="hashed-password",
        )

    fake_session.add.assert_called_once()
    fake_session.flush.assert_awaited_once()
    fake_session.refresh.assert_not_awaited()
