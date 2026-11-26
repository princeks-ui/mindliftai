
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from app.schemas.auth import RegisterRequest
from app.services.auth_service import AuthService, RegistrationError


@pytest.fixture
def fake_session():
    """Provide a mocked async database session."""
    return AsyncMock()


@pytest.fixture
def registration_data():
    return RegisterRequest(
        full_name="Test Student",
        email="student@example.com",
        password="SecurePass123!",
        consent_accepted=True,
    )


@pytest.mark.asyncio
async def test_register_success(fake_session, registration_data):
    """A new user should be registered with a profile and verification token."""

    new_user = SimpleNamespace(
        id="new-user-id",
        email="student@example.com",
    )

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=None,
    ) as get_by_email, patch(
        "app.services.auth_service.hash_password",
        return_value="hashed-password",
    ) as hash_password, patch(
        "app.services.auth_service.UserRepository.create",
        new_callable=AsyncMock,
        return_value=new_user,
    ) as create_user, patch(
        "app.services.auth_service.ProfileRepository.create",
        new_callable=AsyncMock,
    ) as create_profile, patch(
        "app.services.auth_service.ConsentRepository.create",
        new_callable=AsyncMock,
    ) as create_consent, patch(
        "app.services.auth_service.EmailVerificationService.create_verification_token",
        new_callable=AsyncMock,
        return_value="test-verification-token",
    ) as create_token:

        result_user, verification_token = await AuthService.register_user(
            fake_session,
            registration_data,
        )

    assert result_user is new_user
    assert verification_token == "test-verification-token"

    get_by_email.assert_awaited_once_with(
        fake_session,
        "student@example.com",
    )
    hash_password.assert_called_once_with("SecurePass123!")

    create_user.assert_awaited_once_with(
        fake_session,
        email="student@example.com",
        password_hash="hashed-password",
    )

    create_profile.assert_awaited_once_with(
        fake_session,
        user_id="new-user-id",
        full_name="Test Student",
    )

    create_consent.assert_awaited_once()
    consent_kwargs = create_consent.await_args.kwargs
    assert consent_kwargs["user_id"] == "new-user-id"
    assert consent_kwargs["is_granted"] is True

    create_token.assert_awaited_once_with(
        fake_session,
        user_id="new-user-id",
    )

    fake_session.commit.assert_awaited_once()
    fake_session.refresh.assert_awaited_once_with(new_user)
    fake_session.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_normalizes_email(fake_session):
    """Registration should store email in lowercase."""

    data = RegisterRequest(
        full_name="Test Student",
        email="STUDENT@EXAMPLE.COM",
        password="SecurePass123!",
        consent_accepted=True,
    )

    new_user = SimpleNamespace(id="new-user-id")

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=None,
    ), patch(
        "app.services.auth_service.hash_password",
        return_value="hashed-password",
    ), patch(
        "app.services.auth_service.UserRepository.create",
        new_callable=AsyncMock,
        return_value=new_user,
    ) as create_user, patch(
        "app.services.auth_service.ProfileRepository.create",
        new_callable=AsyncMock,
    ), patch(
        "app.services.auth_service.ConsentRepository.create",
        new_callable=AsyncMock,
    ), patch(
        "app.services.auth_service.EmailVerificationService.create_verification_token",
        new_callable=AsyncMock,
        return_value="test-verification-token",
    ) as create_token:

        result_user, verification_token = await AuthService.register_user(
            fake_session,
            data,
        )

    assert result_user is new_user
    assert verification_token == "test-verification-token"

    create_user.assert_awaited_once_with(
        fake_session,
        email="student@example.com",
        password_hash="hashed-password",
    )

    create_token.assert_awaited_once_with(
        fake_session,
        user_id="new-user-id",
    )


@pytest.mark.asyncio
async def test_register_rejects_existing_email(
    fake_session,
    registration_data,
):
    """Registration must reject an email that already exists."""

    existing_user = SimpleNamespace(
        id="existing-user-id",
        email="student@example.com",
    )

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=existing_user,
    ) as get_by_email:

        with pytest.raises(RegistrationError) as exc_info:
            await AuthService.register_user(
                fake_session,
                registration_data,
            )

    assert "already exists" in str(exc_info.value)
    get_by_email.assert_awaited_once()
    fake_session.commit.assert_not_awaited()
    fake_session.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_handles_integrity_error(
    fake_session,
    registration_data,
):
    """Database integrity errors should trigger rollback."""

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=None,
    ), patch(
        "app.services.auth_service.hash_password",
        return_value="hashed-password",
    ), patch(
        "app.services.auth_service.UserRepository.create",
        new_callable=AsyncMock,
        side_effect=IntegrityError(
            "INSERT",
            {},
            Exception("Duplicate entry"),
        ),
    ):

        with pytest.raises(RegistrationError) as exc_info:
            await AuthService.register_user(
                fake_session,
                registration_data,
            )

    assert "already exists" in str(exc_info.value)
    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_rolls_back_on_profile_creation_error(
    fake_session,
    registration_data,
):
    """Profile creation errors should rollback the transaction."""

    new_user = SimpleNamespace(id="new-user-id")

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=None,
    ), patch(
        "app.services.auth_service.hash_password",
        return_value="hashed-password",
    ), patch(
        "app.services.auth_service.UserRepository.create",
        new_callable=AsyncMock,
        return_value=new_user,
    ), patch(
        "app.services.auth_service.ProfileRepository.create",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Profile creation failed"),
    ):

        with pytest.raises(
            RuntimeError,
            match="Profile creation failed",
        ):
            await AuthService.register_user(
                fake_session,
                registration_data,
            )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_rolls_back_on_unexpected_error(
    fake_session,
    registration_data,
):
    """Unexpected errors during registration should rollback."""

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=None,
    ), patch(
        "app.services.auth_service.hash_password",
        return_value="hashed-password",
    ), patch(
        "app.services.auth_service.UserRepository.create",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Database unavailable"),
    ):

        with pytest.raises(
            RuntimeError,
            match="Database unavailable",
        ):
            await AuthService.register_user(
                fake_session,
                registration_data,
            )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_authenticate_returns_none_for_unknown_email(fake_session):
    """Login must fail when the email does not exist."""

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=None,
    ):
        result = await AuthService.authenticate_user(
            fake_session,
            email="unknown@example.com",
            password="SecurePass123!",
        )

    assert result is None


@pytest.mark.asyncio
async def test_authenticate_rejects_inactive_user(fake_session):
    """Inactive accounts must not authenticate."""

    inactive_user = SimpleNamespace(
        email="student@example.com",
        is_active=False,
        is_verified=True,
        password_hash="unused",
    )

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=inactive_user,
    ):
        with patch(
            "app.services.auth_service.verify_password"
        ) as verify_password:
            result = await AuthService.authenticate_user(
                fake_session,
                email="student@example.com",
                password="SecurePass123!",
            )

    assert result is None
    verify_password.assert_not_called()


@pytest.mark.asyncio
async def test_authenticate_rejects_wrong_password(fake_session):
    """Incorrect passwords must not authenticate."""

    active_user = SimpleNamespace(
        email="student@example.com",
        is_active=True,
        is_verified=True,
        password_hash="stored-password-hash",
    )

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=active_user,
    ):
        with patch(
            "app.services.auth_service.verify_password",
            return_value=False,
        ):
            result = await AuthService.authenticate_user(
                fake_session,
                email="student@example.com",
                password="WrongPassword123!",
            )

    assert result is None


@pytest.mark.asyncio
async def test_authenticate_accepts_valid_password(fake_session):
    """Verified users with correct credentials should authenticate."""

    active_user = SimpleNamespace(
        id="test-user-id",
        email="student@example.com",
        is_active=True,
        is_verified=True,
        password_hash="stored-password-hash",
    )

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=active_user,
    ):
        with patch(
            "app.services.auth_service.verify_password",
            return_value=True,
        ):
            result = await AuthService.authenticate_user(
                fake_session,
                email="student@example.com",
                password="SecurePass123!",
            )

    assert result is active_user


@pytest.mark.asyncio
async def test_authenticate_normalizes_email(fake_session):
    """Login should search using a lowercase email."""

    active_user = SimpleNamespace(
        id="test-user-id",
        email="student@example.com",
        is_active=True,
        is_verified=True,
        password_hash="stored-password-hash",
    )

    with patch(
        "app.services.auth_service.UserRepository.get_by_email",
        new_callable=AsyncMock,
        return_value=active_user,
    ) as get_by_email, patch(
        "app.services.auth_service.verify_password",
        return_value=True,
    ):

        result = await AuthService.authenticate_user(
            fake_session,
            email="STUDENT@EXAMPLE.COM",
            password="SecurePass123!",
        )

    assert result is active_user

    get_by_email.assert_awaited_once_with(
        fake_session,
        "student@example.com",
    )
