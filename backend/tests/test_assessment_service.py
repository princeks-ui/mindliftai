from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.models.consent import ConsentType
from app.models.assessment import AssessmentStatus
from app.schemas.assessment import (
    AssessmentAnswerSubmitRequest,
    AssessmentType,
)
from app.services.assessment_service import (
    AssessmentConsentRequiredError,
    AssessmentService,
    AssessmentSubmissionError,
)


@pytest.fixture
def fake_session(monkeypatch):
    session = AsyncMock()
    session.add = MagicMock()

    monkeypatch.setattr(
        "app.services.assessment_service.ConsentRepository.get_latest",
        AsyncMock(return_value=SimpleNamespace(is_granted=True)),
    )

    return session


@pytest.mark.asyncio
async def test_create_assessment_rejects_missing_consent(fake_session):
    user_id = uuid4()

    with patch(
        "app.services.assessment_service.ConsentRepository.get_latest",
        new_callable=AsyncMock,
        return_value=None,
    ):
        with pytest.raises(AssessmentConsentRequiredError):
            await AssessmentService.create_assessment(
                fake_session,
                user_id=user_id,
                assessment_type=AssessmentType.STUDENT_WELLBEING,
            )

    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_assessment_rejects_revoked_consent(fake_session):
    user_id = uuid4()
    revoked_consent = SimpleNamespace(is_granted=False)

    with patch(
        "app.services.assessment_service.ConsentRepository.get_latest",
        new_callable=AsyncMock,
        return_value=revoked_consent,
    ):
        with pytest.raises(AssessmentConsentRequiredError):
            await AssessmentService.create_assessment(
                fake_session,
                user_id=user_id,
                assessment_type=AssessmentType.STUDENT_WELLBEING,
            )

    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_submit_answers_rejects_unknown_assessment(fake_session):
    assessment_id = uuid4()
    user_id = uuid4()

    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    fake_session.execute.return_value = result

    request = AssessmentAnswerSubmitRequest(
    answers=[
        {
            "question_id": uuid4(),
            "answer_score": 3,
        }
        for _ in range(5)
    ]
)

    with pytest.raises(AssessmentSubmissionError, match="Assessment not found"):
        await AssessmentService.submit_answers(
            fake_session,
            assessment_id=assessment_id,
            user_id=user_id,
            data=request,
        )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_submit_answers_rejects_completed_assessment(fake_session):
    assessment = SimpleNamespace(
        id=uuid4(),
        user_id=uuid4(),
        status=AssessmentStatus.COMPLETED,
        assessment_type="student_wellbeing",
    )

    result = MagicMock()
    result.scalar_one_or_none.return_value = assessment
    fake_session.execute.return_value = result

    request = AssessmentAnswerSubmitRequest(
    answers=[
        {
            "question_id": uuid4(),
            "answer_score": 3,
        }
        for _ in range(5)
    ]
)

    with pytest.raises(
        AssessmentSubmissionError,
        match="Only an in-progress assessment can be submitted",
    ):
        await AssessmentService.submit_answers(
            fake_session,
            assessment_id=assessment.id,
            user_id=assessment.user_id,
            data=request,
        )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_list_assessments_delegates_pagination(fake_session):
    user_id = uuid4()
    expected_assessments = [
        SimpleNamespace(id=uuid4()),
        SimpleNamespace(id=uuid4()),
    ]

    with patch(
        "app.services.assessment_service.AssessmentRepository.list_by_user",
        new_callable=AsyncMock,
        return_value=(expected_assessments, 8),
    ) as list_by_user:
        assessments, total = await AssessmentService.list_assessments(
            fake_session,
            user_id=user_id,
            limit=5,
            offset=5,
        )

    assert assessments == expected_assessments
    assert total == 8

    list_by_user.assert_awaited_once_with(
        fake_session,
        user_id=user_id,
        limit=5,
        offset=5,
    )


@pytest.mark.asyncio
async def test_get_assessment_uses_user_scoped_repository(fake_session):
    user_id = uuid4()
    assessment_id = uuid4()
    expected_assessment = SimpleNamespace(id=assessment_id)

    with patch(
        "app.services.assessment_service.AssessmentRepository.get_by_id",
        new_callable=AsyncMock,
        return_value=expected_assessment,
    ) as get_by_id:
        result = await AssessmentService.get_assessment(
            fake_session,
            assessment_id=assessment_id,
            user_id=user_id,
        )

    assert result is expected_assessment

    get_by_id.assert_awaited_once_with(
        fake_session,
        assessment_id=assessment_id,
        user_id=user_id,
    )


@pytest.mark.asyncio
async def test_create_assessment_success(fake_session):
    user_id = uuid4()
    consent = SimpleNamespace(is_granted=True)
    assessment = SimpleNamespace(id=uuid4())

    with patch(
        "app.services.assessment_service.ConsentRepository.get_latest",
        new_callable=AsyncMock,
        return_value=consent,
    ), patch(
        "app.services.assessment_service.AssessmentRepository.create",
        new_callable=AsyncMock,
        return_value=assessment,
    ) as create:

        result = await AssessmentService.create_assessment(
            fake_session,
            user_id=user_id,
            assessment_type=AssessmentType.STUDENT_WELLBEING,
        )

    assert result is assessment
    create.assert_awaited_once_with(
        fake_session,
        user_id=user_id,
        assessment_type="student_wellbeing",
    )
    fake_session.commit.assert_awaited_once()
    fake_session.refresh.assert_awaited_once_with(assessment)


@pytest.mark.asyncio
async def test_create_assessment_rolls_back_on_repository_error(fake_session):
    user_id = uuid4()
    consent = SimpleNamespace(is_granted=True)

    with patch(
        "app.services.assessment_service.ConsentRepository.get_latest",
        new_callable=AsyncMock,
        return_value=consent,
    ), patch(
        "app.services.assessment_service.AssessmentRepository.create",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Database failure"),
    ):
        with pytest.raises(RuntimeError, match="Database failure"):
            await AssessmentService.create_assessment(
                fake_session,
                user_id=user_id,
                assessment_type=AssessmentType.STUDENT_WELLBEING,
            )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


def make_submission_test_data(question_count=5):
    assessment_id = uuid4()
    user_id = uuid4()

    assessment = SimpleNamespace(
        id=assessment_id,
        user_id=user_id,
        status=AssessmentStatus.IN_PROGRESS,
        assessment_type="student_wellbeing",
        total_score=None,
        completed_at=None,
    )

    questions = [
        SimpleNamespace(
            id=uuid4(),
            question_order=index + 1,
            min_score=0,
            max_score=5,
        )
        for index in range(question_count)
    ]

    answers = [
        SimpleNamespace(
            question_id=question.id,
            answer_score=3,
        )
        for question in questions
    ]

    request = SimpleNamespace(answers=answers)

    return assessment, questions, request


@pytest.mark.asyncio
async def test_submit_answers_rejects_unsupported_assessment_type(
    fake_session,
):
    assessment, _, request = make_submission_test_data()

    assessment.assessment_type = "unsupported_type"

    result = MagicMock()
    result.scalar_one_or_none.return_value = assessment
    fake_session.execute.return_value = result

    with pytest.raises(
        AssessmentSubmissionError,
        match="Unsupported assessment type",
    ):
        await AssessmentService.submit_answers(
            fake_session,
            assessment_id=assessment.id,
            user_id=assessment.user_id,
            data=request,
        )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("question_count", [4, 6])
async def test_submit_answers_rejects_incorrect_question_count(
    fake_session,
    question_count,
):
    assessment, questions, request = make_submission_test_data(
        question_count=question_count
    )

    assessment_result = MagicMock()
    assessment_result.scalar_one_or_none.return_value = assessment

    questions_result = MagicMock()
    questions_result.scalars.return_value.all.return_value = questions

    fake_session.execute = AsyncMock(
        side_effect=[assessment_result, questions_result]
    )

    with pytest.raises(
        AssessmentSubmissionError,
        match="questionnaire is not configured correctly",
    ):
        await AssessmentService.submit_answers(
            fake_session,
            assessment_id=assessment.id,
            user_id=assessment.user_id,
            data=request,
        )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_submit_answers_rejects_score_outside_question_range(
    fake_session,
):
    assessment, questions, request = make_submission_test_data()

    request.answers[0].answer_score = 6

    assessment_result = MagicMock()
    assessment_result.scalar_one_or_none.return_value = assessment

    questions_result = MagicMock()
    questions_result.scalars.return_value.all.return_value = questions

    fake_session.execute = AsyncMock(
        side_effect=[assessment_result, questions_result]
    )

    with pytest.raises(
        AssessmentSubmissionError,
        match="outside the allowed range",
    ):
        await AssessmentService.submit_answers(
            fake_session,
            assessment_id=assessment.id,
            user_id=assessment.user_id,
            data=request,
        )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_submit_answers_rolls_back_on_database_error(fake_session):
    assessment, questions, request = make_submission_test_data()

    assessment_result = MagicMock()
    assessment_result.scalar_one_or_none.return_value = assessment

    questions_result = MagicMock()
    questions_result.scalars.return_value.all.return_value = questions

    existing_answers_result = MagicMock()
    existing_answers_result.scalar_one.return_value = 0

    fake_session.execute = AsyncMock(
        side_effect=[
            assessment_result,
            questions_result,
            existing_answers_result,
        ]
    )

    fake_session.flush.side_effect = RuntimeError("Database failure")

    with pytest.raises(RuntimeError, match="Database failure"):
        await AssessmentService.submit_answers(
            fake_session,
            assessment_id=assessment.id,
            user_id=assessment.user_id,
            data=request,
        )

    assert fake_session.add.call_count == 5
    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()
