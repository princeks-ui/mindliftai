
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.repositories.assessment_repository import AssessmentRepository


@pytest.fixture
def fake_session():
    return AsyncMock()


@pytest.fixture
def sample_assessment():
    return SimpleNamespace(
        id=uuid4(),
        user_id=uuid4(),
        assessment_type="student_wellbeing",
    )


@pytest.mark.asyncio
async def test_get_by_id_returns_assessment(
    fake_session,
    sample_assessment,
):
    result = Mock()
    result.scalar_one_or_none.return_value = sample_assessment
    fake_session.execute.return_value = result

    assessment = await AssessmentRepository.get_by_id(
        fake_session,
        assessment_id=sample_assessment.id,
        user_id=sample_assessment.user_id,
    )

    assert assessment is sample_assessment
    fake_session.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_by_id_returns_none_when_not_found(fake_session):
    result = Mock()
    result.scalar_one_or_none.return_value = None
    fake_session.execute.return_value = result

    assessment = await AssessmentRepository.get_by_id(
        fake_session,
        assessment_id=uuid4(),
        user_id=uuid4(),
    )

    assert assessment is None
    fake_session.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_list_by_user_returns_assessments_and_total(
    fake_session,
    sample_assessment,
):
    assessments = [sample_assessment]

    count_result = Mock()
    count_result.scalar_one.return_value = 5

    assessments_result = Mock()
    scalars_result = Mock()
    scalars_result.all.return_value = assessments
    assessments_result.scalars.return_value = scalars_result

    fake_session.execute = AsyncMock(
        side_effect=[count_result, assessments_result]
    )

    items, total = await AssessmentRepository.list_by_user(
        fake_session,
        user_id=sample_assessment.user_id,
        limit=10,
        offset=0,
    )

    assert items == assessments
    assert total == 5
    assert fake_session.execute.await_count == 2


@pytest.mark.asyncio
async def test_list_by_user_returns_empty_list(
    fake_session,
    sample_assessment,
):
    count_result = Mock()
    count_result.scalar_one.return_value = 0

    assessments_result = Mock()
    scalars_result = Mock()
    scalars_result.all.return_value = []
    assessments_result.scalars.return_value = scalars_result

    fake_session.execute = AsyncMock(
        side_effect=[count_result, assessments_result]
    )

    items, total = await AssessmentRepository.list_by_user(
        fake_session,
        user_id=sample_assessment.user_id,
        limit=10,
        offset=0,
    )

    assert items == []
    assert total == 0
    assert fake_session.execute.await_count == 2


@pytest.mark.asyncio
async def test_list_by_user_respects_pagination(
    fake_session,
    sample_assessment,
):
    count_result = Mock()
    count_result.scalar_one.return_value = 25

    assessments_result = Mock()
    scalars_result = Mock()
    scalars_result.all.return_value = [sample_assessment]
    assessments_result.scalars.return_value = scalars_result

    fake_session.execute = AsyncMock(
        side_effect=[count_result, assessments_result]
    )

    items, total = await AssessmentRepository.list_by_user(
        fake_session,
        user_id=sample_assessment.user_id,
        limit=5,
        offset=10,
    )

    assert len(items) == 1
    assert total == 25
    assert fake_session.execute.await_count == 2
