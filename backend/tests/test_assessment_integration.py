import asyncio
import selectors
import sys
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.assessment import Assessment, AssessmentStatus
from app.models.assessment_answer import AssessmentAnswer
from app.models.assessment_question import AssessmentQuestion
from app.models.consent import Consent, ConsentType
from app.models.user import User, UserRole
from app.schemas.assessment import (
    AssessmentAnswerSubmitRequest,
    AssessmentType,
)
from app.services.assessment_service import (
    AssessmentConsentRequiredError,
    AssessmentService,
    AssessmentSubmissionError,
)


def run_with_selector_loop(coroutine):
    """Use a SelectorEventLoop for psycopg async connections on Windows."""
    if sys.platform == "win32":
        return asyncio.run(
            coroutine,
            loop_factory=lambda: asyncio.SelectorEventLoop(
                selectors.SelectSelector()
            ),
        )

    return asyncio.run(coroutine)


def get_test_url(database_url: str):
    """Allow integration tests to connect only to mindlift_test."""
    url = make_url(database_url)

    if url.database != "mindlift_test":
        raise AssertionError(
            "Integration tests may only use mindlift_test."
        )

    if url.drivername != "postgresql+psycopg":
        raise AssertionError(
            "Expected the postgresql+psycopg driver."
        )

    return url


async def create_test_user(session):
    """Create a unique user for an integration test."""
    user = User(
        email=f"assessment-integration-{uuid4().hex}@example.com",
        password_hash="integration-test-placeholder",
        role=UserRole.STUDENT,
        is_active=True,
        is_verified=False,
    )

    session.add(user)
    await session.flush()
    return user


async def create_questions(session):
    """Load the five existing active WHO-5 questions."""
    result = await session.execute(
        select(AssessmentQuestion)
        .where(
            AssessmentQuestion.assessment_type == "student_wellbeing",
            AssessmentQuestion.is_active.is_(True),
        )
        .order_by(AssessmentQuestion.question_order.asc())
    )

    questions = list(result.scalars().all())

    if len(questions) != 5:
        raise AssertionError(
            f"Expected 5 active WHO-5 questions, found {len(questions)}."
        )

    return questions


async def grant_wellness_consent(session, user_id):
    """Create wellness assessment consent for a test user."""
    consent = Consent(
        user_id=user_id,
        consent_type=ConsentType.WELLNESS_ASSESSMENT,
        is_granted=True,
        policy_version="integration-test-v1",
        granted_at=datetime.now(timezone.utc),
        revoked_at=None,
    )

    session.add(consent)
    await session.flush()
    return consent


def test_assessment_creation_requires_consent(
    integration_database_url: str,
):
    async def run_test():
        url = get_test_url(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)
        sessions = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

        try:
            async with sessions() as session:
                user = await create_test_user(session)
                user_id = user.id
                await session.commit()

                with pytest.raises(AssessmentConsentRequiredError):
                    await AssessmentService.create_assessment(
                        session,
                        user_id=user_id,
                        assessment_type=AssessmentType.STUDENT_WELLBEING,
                    )

                result = await session.execute(
                    select(Assessment).where(
                        Assessment.user_id == user_id
                    )
                )

                assert result.scalars().all() == []

        finally:
            await engine.dispose()

    run_with_selector_loop(run_test())


def test_assessment_creation_with_consent_succeeds(
    integration_database_url: str,
):
    async def run_test():
        url = get_test_url(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)
        sessions = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

        try:
            async with sessions() as session:
                user = await create_test_user(session)
                user_id = user.id

                await grant_wellness_consent(session, user_id)
                await session.commit()

                assessment = await AssessmentService.create_assessment(
                    session,
                    user_id=user_id,
                    assessment_type=AssessmentType.STUDENT_WELLBEING,
                )

                assert assessment.id is not None
                assert assessment.user_id == user_id
                assert assessment.assessment_type == "student_wellbeing"
                assert assessment.status == AssessmentStatus.IN_PROGRESS
                assert assessment.total_score is None

        finally:
            await engine.dispose()

    run_with_selector_loop(run_test())


def test_valid_answers_complete_assessment_and_calculate_score(
    integration_database_url: str,
):
    async def run_test():
        url = get_test_url(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)
        sessions = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

        try:
            async with sessions() as session:
                user = await create_test_user(session)
                user_id = user.id

                await grant_wellness_consent(session, user_id)
                await session.commit()

                questions = await create_questions(session)

                assessment = await AssessmentService.create_assessment(
                    session,
                    user_id=user_id,
                    assessment_type=AssessmentType.STUDENT_WELLBEING,
                )
                assessment_id = assessment.id

                request = AssessmentAnswerSubmitRequest(
                    answers=[
                        {
                            "question_id": str(question.id),
                            "answer_score": score,
                        }
                        for question, score in zip(
                            questions,
                            [1, 2, 3, 4, 5],
                        )
                    ]
                )

                result = await AssessmentService.submit_answers(
                    session,
                    assessment_id=assessment_id,
                    user_id=user_id,
                    data=request,
                )

                assert result["total_score"] == 15
                assert result["percentage_score"] == 60
                assert result["status"] == AssessmentStatus.COMPLETED

                saved = await session.get(Assessment, assessment_id)

                assert saved is not None
                assert saved.total_score == 15
                assert saved.status == AssessmentStatus.COMPLETED
                assert saved.completed_at is not None

                answers_result = await session.execute(
                    select(AssessmentAnswer).where(
                        AssessmentAnswer.assessment_id == assessment_id
                    )
                )

                saved_answers = answers_result.scalars().all()

                assert len(saved_answers) == 5
                assert sum(
                    answer.answer_score for answer in saved_answers
                ) == 15

        finally:
            await engine.dispose()

    run_with_selector_loop(run_test())


def test_submission_rejects_invalid_question_ids(
    integration_database_url: str,
):
    async def run_test():
        url = get_test_url(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)
        sessions = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

        try:
            async with sessions() as session:
                user = await create_test_user(session)
                user_id = user.id

                await grant_wellness_consent(session, user_id)
                await session.commit()

                questions = await create_questions(session)

                assessment = await AssessmentService.create_assessment(
                    session,
                    user_id=user_id,
                    assessment_type=AssessmentType.STUDENT_WELLBEING,
                )
                assessment_id = assessment.id

                request = AssessmentAnswerSubmitRequest(
                    answers=[
                        {
                            "question_id": str(question.id),
                            "answer_score": 3,
                        }
                        for question in questions[:4]
                    ]
                    + [
                        {
                            "question_id": str(uuid4()),
                            "answer_score": 3,
                        }
                    ]
                )

                with pytest.raises(AssessmentSubmissionError):
                    await AssessmentService.submit_answers(
                        session,
                        assessment_id=assessment_id,
                        user_id=user_id,
                        data=request,
                    )

                saved = await session.get(Assessment, assessment_id)

                assert saved is not None
                assert saved.status == AssessmentStatus.IN_PROGRESS
                assert saved.total_score is None

        finally:
            await engine.dispose()

    run_with_selector_loop(run_test())


def test_completed_assessment_rejects_resubmission(
    integration_database_url: str,
):
    async def run_test():
        url = get_test_url(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)
        sessions = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

        try:
            async with sessions() as session:
                user = await create_test_user(session)
                user_id = user.id

                await grant_wellness_consent(session, user_id)
                await session.commit()

                questions = await create_questions(session)

                assessment = await AssessmentService.create_assessment(
                    session,
                    user_id=user_id,
                    assessment_type=AssessmentType.STUDENT_WELLBEING,
                )
                assessment_id = assessment.id

                request = AssessmentAnswerSubmitRequest(
                    answers=[
                        {
                            "question_id": str(question.id),
                            "answer_score": 2,
                        }
                        for question in questions
                    ]
                )

                await AssessmentService.submit_answers(
                    session,
                    assessment_id=assessment_id,
                    user_id=user_id,
                    data=request,
                )

                with pytest.raises(AssessmentSubmissionError):
                    await AssessmentService.submit_answers(
                        session,
                        assessment_id=assessment_id,
                        user_id=user_id,
                        data=request,
                    )

                saved = await session.get(Assessment, assessment_id)

                assert saved is not None
                assert saved.status == AssessmentStatus.COMPLETED
                assert saved.total_score == 10

        finally:
            await engine.dispose()

    run_with_selector_loop(run_test())