from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.models.assessment import AssessmentStatus
from app.models.consent import ConsentType
from app.schemas.assessment import (
    AssessmentAnswerSubmitRequest,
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


def make_questions():
    return [
        SimpleNamespace(
            id=uuid4(),
            question_order=index + 1,
            min_score=0,
            max_score=5,
            is_active=True,
        )
        for index in range(5)
    ]


def make_request(questions, scores):
    return AssessmentAnswerSubmitRequest(
        answers=[
            {
                "question_id": str(question.id),
                "answer_score": score,
            }
            for question, score in zip(questions, scores)
        ]
    )


def make_assessment():
    return SimpleNamespace(
        id=uuid4(),
        user_id=uuid4(),
        status=AssessmentStatus.IN_PROGRESS,
        assessment_type="student_wellbeing",
        total_score=None,
        completed_at=None,
    )


def setup_submission_session(session, assessment, questions):
    assessment_result = MagicMock()
    assessment_result.scalar_one_or_none.return_value = assessment

    questions_result = MagicMock()
    questions_result.scalars.return_value.all.return_value = questions

    existing_answers_result = MagicMock()
    existing_answers_result.scalar_one.return_value = 0

    session.execute.side_effect = [
        assessment_result,
        questions_result,
        existing_answers_result,
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("scores", "expected_total", "expected_percentage"),
    [
        ([0, 0, 0, 0, 0], 0, 0),
        ([1, 2, 3, 4, 5], 15, 60),
        ([5, 5, 5, 5, 5], 25, 100),
    ],
)
async def test_submission_calculates_who5_score(
    fake_session,
    scores,
    expected_total,
    expected_percentage,
):
    assessment = make_assessment()
    questions = make_questions()
    request = make_request(questions, scores)

    setup_submission_session(fake_session, assessment, questions)

    result = await AssessmentService.submit_answers(
        fake_session,
        assessment_id=assessment.id,
        user_id=assessment.user_id,
        data=request,
    )

    assert result["total_score"] == expected_total
    assert result["percentage_score"] == expected_percentage
    assert assessment.status == AssessmentStatus.COMPLETED
    assert assessment.total_score == expected_total
    assert assessment.completed_at is not None

    assert fake_session.add.call_count == 5
    fake_session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_submission_rejects_unexpected_question_ids(fake_session):
    assessment = make_assessment()
    questions = make_questions()

    request = make_request(
        questions[:4] + [
            SimpleNamespace(id=uuid4())
        ],
        [1, 2, 3, 4, 5],
    )

    setup_submission_session(fake_session, assessment, questions)

    with pytest.raises(
        AssessmentSubmissionError,
        match="one answer for each active questionnaire question",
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
async def test_submission_rejects_existing_answers(fake_session):
    assessment = make_assessment()
    questions = make_questions()
    request = make_request(questions, [1, 2, 3, 4, 5])

    # First query: find the assessment
    assessment_result = MagicMock()
    assessment_result.scalar_one_or_none.return_value = assessment

    # Second query: retrieve the five active questions
    questions_result = MagicMock()
    questions_result.scalars.return_value.all.return_value = questions

    # Third query: simulate answers already existing
    existing_answers_result = MagicMock()
    existing_answers_result.scalar_one.return_value = 5

    fake_session.execute.side_effect = [
        assessment_result,
        questions_result,
        existing_answers_result,
    ]

    with pytest.raises(
        AssessmentSubmissionError,
        match="Answers already exist",
    ):
        await AssessmentService.submit_answers(
            fake_session,
            assessment_id=assessment.id,
            user_id=assessment.user_id,
            data=request,
        )

    fake_session.rollback.assert_awaited_once()
    fake_session.commit.assert_not_awaited()