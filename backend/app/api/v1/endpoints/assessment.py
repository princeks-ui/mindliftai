from uuid import UUID

from sqlalchemy.orm import selectinload

from app.models.assessment import Assessment
from app.schemas.assessment import AssessmentDetailResponse
from sqlalchemy.orm import selectinload
from app.models.assessment import Assessment
from app.schemas.assessment import AssessmentDetailResponse 
from app.models.assessment_answer import AssessmentAnswer

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.models.assessment_question import AssessmentQuestion
from app.models.user import User
from app.schemas.assessment import (
    AssessmentAnswerSubmitRequest,
    AssessmentCreateRequest,
    AssessmentListResponse,
    AssessmentQuestionResponse,
    AssessmentResponse,
    AssessmentSubmissionResponse,
)
from app.services.assessment_service import (
    AssessmentConsentRequiredError,
    AssessmentService,
    AssessmentSubmissionError,
)

router = APIRouter(
    prefix="/assessments",
    tags=["Wellness Assessments"],
)


@router.get(
    "/questions",
    response_model=list[AssessmentQuestionResponse],
    status_code=status.HTTP_200_OK,
)
async def get_assessment_questions(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[AssessmentQuestionResponse]:
    """Return active WHO-5 questions in their configured order."""

    statement = (
        select(AssessmentQuestion)
        .where(
            AssessmentQuestion.assessment_type == "student_wellbeing",
            AssessmentQuestion.is_active.is_(True),
        )
        .order_by(AssessmentQuestion.question_order.asc())
    )

    result = await session.execute(statement)
    questions = result.scalars().all()

    if len(questions) != 5:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The WHO-5 questionnaire is not configured correctly.",
        )

    return [
        AssessmentQuestionResponse.model_validate(question)
        for question in questions
    ]


@router.post(
    "",
    response_model=AssessmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_assessment(
    data: AssessmentCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AssessmentResponse:
    """Create a new wellness assessment."""

    try:
        assessment = await AssessmentService.create_assessment(
            session,
            user_id=current_user.id,
            assessment_type=data.assessment_type,
        )
    except AssessmentConsentRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    return AssessmentResponse.model_validate(assessment)


@router.get(
    "",
    response_model=AssessmentListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_assessments(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AssessmentListResponse:
    """List assessments belonging to the authenticated user."""

    assessments, total = await AssessmentService.list_assessments(
        session,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
    )

    return AssessmentListResponse(
        items=[
            AssessmentResponse.model_validate(item)
            for item in assessments
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{assessment_id}/answers",
    response_model=AssessmentSubmissionResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_assessment_answers(
    assessment_id: UUID,
    data: AssessmentAnswerSubmitRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AssessmentSubmissionResponse:
    """Submit and score all answers for a wellness assessment."""

    try:
        result = await AssessmentService.submit_answers(
            session,
            assessment_id=assessment_id,
            user_id=current_user.id,
            data=data,
        )
    except AssessmentSubmissionError as exc:
        message = str(exc)

        if message == "Assessment not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message,
        ) from exc

    return AssessmentSubmissionResponse.model_validate(result)


@router.get(
    "/{assessment_id}",
    response_model=AssessmentDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_assessment(
    assessment_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AssessmentDetailResponse:
    """Retrieve an assessment with individual answers."""

    statement = (
        select(Assessment)
        .options(
            selectinload(Assessment.answers).selectinload(
                AssessmentAnswer.question
            )
        )
        .where(
            Assessment.id == assessment_id,
            Assessment.user_id == current_user.id,
        )
    )

    result = await session.execute(statement)
    assessment = result.scalar_one_or_none()

    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment not found.",
        )

    ordered_answers = sorted(
        assessment.answers,
        key=lambda answer: answer.question.question_order,
    )

    return AssessmentDetailResponse(
        id=assessment.id,
        assessment_type=assessment.assessment_type,
        status=assessment.status,
        total_score=assessment.total_score,
        completed_at=assessment.completed_at,
        created_at=assessment.created_at,
        updated_at=assessment.updated_at,
        answers=[
            {
                "id": answer.id,
                "question_id": answer.question_id,
                "question_text": answer.question.question_text,
                "question_order": answer.question.question_order,
                "answer_score": answer.answer_score,
                "answered_at": answer.answered_at,
            }
            for answer in ordered_answers
        ],
    )