from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.assessment import Assessment, AssessmentStatus
from app.models.assessment_answer import AssessmentAnswer
from app.models.assessment_question import AssessmentQuestion
from app.models.consent import ConsentType
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.consent_repository import ConsentRepository
from app.schemas.assessment import (
    AssessmentAnswerSubmitRequest,
    AssessmentType,
)


class AssessmentConsentRequiredError(Exception):
    """Raised when active wellness assessment consent is missing."""


class AssessmentSubmissionError(Exception):
    """Raised when an assessment submission is invalid."""


class AssessmentService:
    """Business logic for wellness assessments."""

    @staticmethod
    async def create_assessment(
        session: AsyncSession,
        *,
        user_id: UUID,
        assessment_type: AssessmentType,
    ) -> Assessment:
        consent = await ConsentRepository.get_latest(
            session,
            user_id=user_id,
            consent_type=ConsentType.WELLNESS_ASSESSMENT,
        )

        if consent is None or not consent.is_granted:
            raise AssessmentConsentRequiredError(
                "Active wellness assessment consent is required."
            )

        try:
            assessment = await AssessmentRepository.create(
                session,
                user_id=user_id,
                assessment_type=assessment_type.value,
            )
            await session.commit()
            await session.refresh(assessment)
            return assessment
        except Exception:
            await session.rollback()
            raise

    @staticmethod
    async def get_assessment(
        session: AsyncSession,
        *,
        assessment_id: UUID,
        user_id: UUID,
    ) -> Assessment | None:
        return await AssessmentRepository.get_by_id(
            session,
            assessment_id=assessment_id,
            user_id=user_id,
        )

    @staticmethod
    async def list_assessments(
        session: AsyncSession,
        *,
        user_id: UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[Assessment], int]:
        return await AssessmentRepository.list_by_user(
            session,
            user_id=user_id,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    async def submit_answers(
        session: AsyncSession,
        *,
        assessment_id: UUID,
        user_id: UUID,
        data: AssessmentAnswerSubmitRequest,
    ) -> dict:
        """Validate and submit all five WHO-5 answers atomically."""

        try:
            # Lock the user's assessment while processing the submission.
            result = await session.execute(
                select(Assessment)
                .where(
                    Assessment.id == assessment_id,
                    Assessment.user_id == user_id,
                )
                .with_for_update()
            )
            assessment = result.scalar_one_or_none()

            if assessment is None:
                raise AssessmentSubmissionError(
                    "Assessment not found."
                )

            if assessment.status != AssessmentStatus.IN_PROGRESS:
                raise AssessmentSubmissionError(
                    "Only an in-progress assessment can be submitted."
                )
            if assessment.assessment_type != "student_wellbeing":
                raise AssessmentSubmissionError(
                    "Unsupported assessment type."
                )
            consent = await ConsentRepository.get_latest(
                session,
                user_id=user_id,
                consent_type=ConsentType.WELLNESS_ASSESSMENT,
            )

            if consent is None or not consent.is_granted:
                raise AssessmentConsentRequiredError(
                    "Active wellness assessment consent is required."
                )

            # Load the active WHO-5 questions.
            question_result = await session.execute(
                select(AssessmentQuestion)
                .where(
                    AssessmentQuestion.assessment_type
                    == assessment.assessment_type,
                    AssessmentQuestion.is_active.is_(True),
                )
                .order_by(AssessmentQuestion.question_order.asc())
            )
            questions = list(question_result.scalars().all())

            if len(questions) != 5:
                raise AssessmentSubmissionError(
                    "The questionnaire is not configured correctly."
                )

            submitted_ids = {
                answer.question_id for answer in data.answers
            }
            expected_ids = {
                question.id for question in questions
            }

            if submitted_ids != expected_ids:
                raise AssessmentSubmissionError(
                    "Submit one answer for each active questionnaire question."
                )

            questions_by_id = {
                question.id: question for question in questions
            }

            for answer in data.answers:
                question = questions_by_id[answer.question_id]

                if not (
                    question.min_score
                    <= answer.answer_score
                    <= question.max_score
                ):
                    raise AssessmentSubmissionError(
                        "An answer score is outside the allowed range."
                    )

            # Reject duplicate or previously saved answers.
            existing_result = await session.execute(
                select(func.count())
                .select_from(AssessmentAnswer)
                .where(
                    AssessmentAnswer.assessment_id == assessment_id
                )
            )

            if existing_result.scalar_one() != 0:
                raise AssessmentSubmissionError(
                    "Answers already exist for this assessment."
                )

            # Calculate the raw WHO-5 score and percentage on the server.
            raw_score = sum(
                answer.answer_score for answer in data.answers
            )
            percentage_score = raw_score * 4

            for answer in data.answers:
                session.add(
                    AssessmentAnswer(
                        assessment_id=assessment_id,
                        question_id=answer.question_id,
                        answer_score=answer.answer_score,
                    )
                )

            assessment.total_score = raw_score
            assessment.status = AssessmentStatus.COMPLETED
            assessment.completed_at = datetime.now(timezone.utc)

            await session.flush()

            response = {
                "assessment_id": assessment.id,
                "status": assessment.status,
                "total_score": raw_score,
                "percentage_score": percentage_score,
                "completed_at": assessment.completed_at,
            }

            await session.commit()
            return response

        except (
            AssessmentSubmissionError,
            AssessmentConsentRequiredError,
        ):
            await session.rollback()
            raise

        except Exception:
            await session.rollback()
            raise