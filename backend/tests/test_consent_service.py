
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.constants.consent import CONSENT_POLICY_VERSION
from app.schemas.consent import ConsentType
from app.services.consent_service import ConsentService


@pytest.fixture
def fake_session():
    return AsyncMock()


@pytest.fixture
def user_id():
    return uuid4()


@pytest.mark.asyncio
async def test_get_current_consents(fake_session, user_id):
    """Should return current consent records."""

    expected_consents = [
        object(),
        object(),
    ]

    with patch(
        "app.services.consent_service.ConsentRepository.get_current",
        new_callable=AsyncMock,
        return_value=expected_consents,
    ) as get_current:

        result = await ConsentService.get_current_consents(
            fake_session,
            user_id=user_id,
        )

    assert result == expected_consents

    get_current.assert_awaited_once_with(
        fake_session,
        user_id=user_id,
    )


@pytest.mark.asyncio
async def test_get_current_consents_returns_empty_list(
    fake_session,
    user_id,
):
    """Should return an empty list when no consents exist."""

    with patch(
        "app.services.consent_service.ConsentRepository.get_current",
        new_callable=AsyncMock,
        return_value=[],
    ):

        result = await ConsentService.get_current_consents(
            fake_session,
            user_id=user_id,
        )

    assert result == []


@pytest.mark.asyncio
async def test_grant_consent(fake_session, user_id):
    """Should create a granted consent and commit the transaction."""

    expected_consent = object()

    with patch(
        "app.services.consent_service.ConsentRepository.create",
        new_callable=AsyncMock,
        return_value=expected_consent,
    ) as create_consent:

        result = await ConsentService.grant_consent(
            fake_session,
            user_id=user_id,
            consent_type=ConsentType.WELLNESS_ASSESSMENT,
        )

    assert result is expected_consent

    create_consent.assert_awaited_once()

    kwargs = create_consent.await_args.kwargs

    assert kwargs["user_id"] == user_id
    assert kwargs["consent_type"] == ConsentType.WELLNESS_ASSESSMENT
    assert kwargs["is_granted"] is True
    assert kwargs["policy_version"] == CONSENT_POLICY_VERSION
    assert isinstance(kwargs["granted_at"], datetime)
    assert kwargs["granted_at"].tzinfo == UTC
    assert kwargs["revoked_at"] is None

    fake_session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_revoke_consent(fake_session, user_id):
    """Should create a revoked consent and commit the transaction."""

    expected_consent = object()

    with patch(
        "app.services.consent_service.ConsentRepository.create",
        new_callable=AsyncMock,
        return_value=expected_consent,
    ) as create_consent:

        result = await ConsentService.revoke_consent(
            fake_session,
            user_id=user_id,
            consent_type=ConsentType.VOICE_ANALYSIS,
        )

    assert result is expected_consent

    create_consent.assert_awaited_once()

    kwargs = create_consent.await_args.kwargs

    assert kwargs["user_id"] == user_id
    assert kwargs["consent_type"] == ConsentType.VOICE_ANALYSIS
    assert kwargs["is_granted"] is False
    assert kwargs["policy_version"] == CONSENT_POLICY_VERSION
    assert kwargs["granted_at"] is None
    assert isinstance(kwargs["revoked_at"], datetime)
    assert kwargs["revoked_at"].tzinfo == UTC

    fake_session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_grant_consent_propagates_repository_error(
    fake_session,
    user_id,
):
    """Should propagate errors from the consent repository."""

    with patch(
        "app.services.consent_service.ConsentRepository.create",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Consent creation failed"),
    ):

        with pytest.raises(
            RuntimeError,
            match="Consent creation failed",
        ):
            await ConsentService.grant_consent(
                fake_session,
                user_id=user_id,
                consent_type=ConsentType.WELLNESS_ASSESSMENT,
            )

    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_revoke_consent_propagates_repository_error(
    fake_session,
    user_id,
):
    """Should propagate errors from the consent repository."""

    with patch(
        "app.services.consent_service.ConsentRepository.create",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Consent revocation failed"),
    ):

        with pytest.raises(
            RuntimeError,
            match="Consent revocation failed",
        ):
            await ConsentService.revoke_consent(
                fake_session,
                user_id=user_id,
                consent_type=ConsentType.VOICE_ANALYSIS,
            )

    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_grant_consent_commit_error_propagates(
    fake_session,
    user_id,
):
    """Should propagate errors when the database commit fails."""

    fake_session.commit.side_effect = RuntimeError(
        "Database commit failed"
    )

    with patch(
        "app.services.consent_service.ConsentRepository.create",
        new_callable=AsyncMock,
        return_value=object(),
    ):

        with pytest.raises(
            RuntimeError,
            match="Database commit failed",
        ):
            await ConsentService.grant_consent(
                fake_session,
                user_id=user_id,
                consent_type=ConsentType.WELLNESS_ASSESSMENT,
            )

    fake_session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_revoke_consent_commit_error_propagates(
    fake_session,
    user_id,
):
    """Should propagate errors when revocation commit fails."""

    fake_session.commit.side_effect = RuntimeError(
        "Database commit failed"
    )

    with patch(
        "app.services.consent_service.ConsentRepository.create",
        new_callable=AsyncMock,
        return_value=object(),
    ):

        with pytest.raises(
            RuntimeError,
            match="Database commit failed",
        ):
            await ConsentService.revoke_consent(
                fake_session,
                user_id=user_id,
                consent_type=ConsentType.VOICE_ANALYSIS,
            )

    fake_session.commit.assert_awaited_once()
