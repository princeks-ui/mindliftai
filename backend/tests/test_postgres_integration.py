import asyncio
import selectors
import sys
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

from app.models.user import User, UserRole
from app.models.assessment import Assessment, AssessmentStatus
from app.models.assessment_question import AssessmentQuestion
from app.models.assessment_answer import AssessmentAnswer


def run_with_selector_loop(coroutine):
    """Run a coroutine with a SelectorEventLoop on Windows."""
    if sys.platform == "win32":
        return asyncio.run(
            coroutine,
            loop_factory=lambda: asyncio.SelectorEventLoop(
                selectors.SelectSelector()
            ),
        )

    return asyncio.run(coroutine)


def validate_test_database(database_url: str):
    url = make_url(database_url)

    if url.database != "mindlift_test":
        raise AssertionError(
            "Integration tests must only use the mindlift_test database."
        )

    if url.drivername != "postgresql+psycopg":
        raise AssertionError(
            "Expected the postgresql+psycopg driver."
        )

    return url


def test_postgres_connection_targets_test_database(
    integration_database_url: str,
) -> None:
    async def check_connection():
        url = validate_test_database(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)

        try:
            async with engine.connect() as connection:
                result = await connection.exec_driver_sql(
                    "SELECT current_database(), current_user"
                )
                database_name, username = result.one()

                assert database_name == "mindlift_test"
                assert username == "mindlift_app"
        finally:
            await engine.dispose()

    run_with_selector_loop(check_connection())


def test_user_can_be_inserted_and_read_back(
    integration_database_url: str,
) -> None:
    async def check_user_persistence():
        url = validate_test_database(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)
        session_factory = async_sessionmaker(
            engine,
            expire_on_commit=False,
            autoflush=False,
        )

        test_email = f"integration-{uuid4().hex}@example.com"

        try:
            async with engine.connect() as connection:
                transaction = await connection.begin()

                try:
                    async with session_factory(
                        bind=connection,
                        join_transaction_mode="create_savepoint",
                    ) as session:
                        user = User(
                            email=test_email,
                            password_hash="integration-test-placeholder",
                            role=UserRole.STUDENT,
                            is_active=True,
                            is_verified=False,
                        )

                        session.add(user)
                        await session.flush()

                        result = await session.execute(
                            select(User).where(User.email == test_email)
                        )
                        saved_user = result.scalar_one()

                        assert saved_user.id == user.id
                        assert saved_user.email == test_email
                        assert saved_user.role == UserRole.STUDENT
                finally:
                    if transaction.is_active:
                        await transaction.rollback()
        finally:
            await engine.dispose()

    run_with_selector_loop(check_user_persistence())


def test_assessment_answers_are_saved_and_score_is_consistent(
    integration_database_url: str,
) -> None:
    async def check_assessment_persistence():
        url = validate_test_database(integration_database_url)
        engine = create_async_engine(url, pool_pre_ping=True)
        session_factory = async_sessionmaker(
            engine,
            expire_on_commit=False,
            autoflush=False,
        )

        unique_email = f"assessment-{uuid4().hex}@example.com"

        try:
            async with engine.connect() as connection:
                transaction = await connection.begin()

                try:
                    async with session_factory(
                        bind=connection,
                        join_transaction_mode="create_savepoint",
                    ) as session:
                        user = User(
                            email=unique_email,
                            password_hash="integration-test-placeholder",
                            role=UserRole.STUDENT,
                            is_active=True,
                            is_verified=False,
                        )
                        session.add(user)
                        await session.flush()

                        assessment = Assessment(
                            user_id=user.id,
                            assessment_type="student_wellbeing",
                            status=AssessmentStatus.COMPLETED,
                            total_score=15,
                        )
                        session.add(assessment)
                        await session.flush()

                        questions = [
                            AssessmentQuestion(
                                assessment_type="student_wellbeing",
                                question_text=(
                                    f"Integration test question {index} "
                                    f"{uuid4().hex}"
                                ),
                                question_order=index,
                                min_score=0,
                                max_score=5,
                                is_required=True,
                                is_active=True,
                            )
                            for index in range(1, 6)
                        ]
                        session.add_all(questions)
                        await session.flush()

                        scores = [1, 2, 3, 4, 5]

                        answers = [
                            AssessmentAnswer(
                                assessment_id=assessment.id,
                                question_id=question.id,
                                answer_score=score,
                            )
                            for question, score in zip(questions, scores)
                        ]
                        session.add_all(answers)
                        await session.flush()

                        result = await session.execute(
                            select(AssessmentAnswer).where(
                                AssessmentAnswer.assessment_id
                                == assessment.id
                            )
                        )
                        saved_answers = list(result.scalars().all())

                        saved_scores = sorted(
                            answer.answer_score
                            for answer in saved_answers
                        )

                        assert len(saved_answers) == 5
                        assert saved_scores == scores
                        assert sum(saved_scores) == assessment.total_score
                        assert assessment.total_score == 15
                finally:
                    if transaction.is_active:
                        await transaction.rollback()
        finally:
            await engine.dispose()

    run_with_selector_loop(check_assessment_persistence())