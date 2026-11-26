
from datetime import datetime, timezone
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.models.consent import Consent, ConsentType
from app.repositories.consent_repository import ConsentRepository


@pytest.fixture
def fake_session():
    session = AsyncMock()
    session.add = Mock()
    return session


@pytest.fixture
def user_id():
    return uuid4()


@pytest.mark.asyncio
async def test_get_latest_returns_consent(fake_session, user_id):
    consent = Mock(spec=Consent)

    result = Mock()
    result.scalar_one_or_none.return_value = consent
    fake_session.execute.return_value = result

    response = await ConsentRepository.get_latest(
        fake_session,
        user_id=user_id,
        consent_type=ConsentType.WELLNESS_ASSESSMENT,
    )

    assert response is consent
    fake_session.execute.assert_awaited_once()
    result.scalar_one_or_none.assert_called_once()


@pytest.mark.asyncio
async def test_get_latest_returns_none(fake_session, user_id):
    result = Mock()
    result.scalar_one_or_none.return_value = None
    fake_session.execute.return_value = result

    response = await ConsentRepository.get_latest(
        fake_session,
        user_id=user_id,
        consent_type=ConsentType.WELLNESS_ASSESSMENT,
    )

    assert response is None
    fake_session.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_current_returns_latest_per_consent_type(
    fake_session,
    user_id,
):
    old_wellness = Mock(spec=Consent)
    old_wellness.consent_type = ConsentType.WELLNESS_ASSESSMENT

    latest_wellness = Mock(spec=Consent)
    latest_wellness.consent_type = ConsentType.WELLNESS_ASSESSMENT

    latest_voice = Mock(spec=Consent)
    latest_voice.consent_type = ConsentType.VOICE_ANALYSIS

    result = Mock()
    result.scalars.return_value.all.return_value = [
        latest_wellness,
        old_wellness,
        latest_voice,
    ]
    fake_session.execute.return_value = result

    response = await ConsentRepository.get_current(
        fake_session,
        user_id=user_id,
    )

    assert response == [latest_wellness, latest_voice]
    fake_session.execute.assert_awaited_once()
    result.scalars.return_value.all.assert_called_once()


@pytest.mark.asyncio
async def test_get_current_returns_empty_list(fake_session, user_id):
    result = Mock()
    result.scalars.return_value.all.return_value = []
    fake_session.execute.return_value = result

    response = await ConsentRepository.get_current(
        fake_session,
        user_id=user_id,
    )

    assert response == []
    fake_session.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_granted_consent(fake_session, user_id):
    granted_at = datetime.now(timezone.utc)

    consent = await ConsentRepository.create(
        fake_session,
        user_id=user_id,
        consent_type=ConsentType.WELLNESS_ASSESSMENT,
        is_granted=True,
        policy_version="1.0",
        granted_at=granted_at,
        revoked_at=None,
    )

    assert isinstance(consent, Consent)
    assert consent.user_id == user_id
    assert consent.consent_type == ConsentType.WELLNESS_ASSESSMENT
    assert consent.is_granted is True
    assert consent.policy_version == "1.0"
    assert consent.granted_at == granted_at
    assert consent.revoked_at is None

    fake_session.add.assert_called_once_with(consent)
    fake_session.flush.assert_awaited_once()
    fake_session.refresh.assert_awaited_once_with(consent)


@pytest.mark.asyncio
async def test_create_revoked_consent(fake_session, user_id):
    revoked_at = datetime.now(timezone.utc)

    consent = await ConsentRepository.create(
        fake_session,
        user_id=user_id,
        consent_type=ConsentType.VOICE_ANALYSIS,
        is_granted=False,
        policy_version="1.0",
        granted_at=None,
        revoked_at=revoked_at,
    )

    assert isinstance(consent, Consent)
    assert consent.is_granted is False
    assert consent.granted_at is None
    assert consent.revoked_at == revoked_at

    fake_session.add.assert_called_once_with(consent)
    fake_session.flush.assert_awaited_once()
    fake_session.refresh.assert_awaited_once_with(consent)


@pytest.mark.asyncio
async def test_create_propagates_flush_error(fake_session, user_id):
    fake_session.flush.side_effect = RuntimeError(
        "Database flush failed"
    )

    with pytest.raises(
        RuntimeError,
        match="Database flush failed",
    ):
        await ConsentRepository.create(
            fake_session,
            user_id=user_id,
            consent_type=ConsentType.WELLNESS_ASSESSMENT,
            is_granted=True,
            policy_version="1.0",
            granted_at=datetime.now(timezone.utc),
            revoked_at=None,
        )

    fake_session.add.assert_called_once()
    fake_session.flush.assert_awaited_once()
    fake_session.refresh.assert_not_awaited()
