from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class AssessmentType(str, Enum):
    STUDENT_WELLBEING = "student_wellbeing"


class AssessmentStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    EXPIRED = "expired"


class AssessmentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_type: AssessmentType = Field(
        default=AssessmentType.STUDENT_WELLBEING
    )


class AssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assessment_type: str
    status: AssessmentStatus
    total_score: int | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AssessmentQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assessment_type: str
    question_text: str
    question_order: int
    min_score: int
    max_score: int
    is_required: bool


class AssessmentListResponse(BaseModel):
    items: list[AssessmentResponse]
    total: int
    limit: int
    offset: int


class AssessmentAnswerItem(BaseModel):
    """A single response to a wellness questionnaire question."""

    model_config = ConfigDict(extra="forbid")

    question_id: UUID
    answer_score: int = Field(ge=0, le=5)


class AssessmentAnswerSubmitRequest(BaseModel):
    """Submit all five WHO-5 responses together."""

    model_config = ConfigDict(extra="forbid")

    answers: list[AssessmentAnswerItem] = Field(
        min_length=5,
        max_length=5,
    )

    @model_validator(mode="after")
    def validate_unique_questions(self):
        question_ids = [
            answer.question_id for answer in self.answers
        ]

        if len(set(question_ids)) != 5:
            raise ValueError(
                "Each WHO-5 question must be answered exactly once."
            )

        return self


class AssessmentSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    assessment_id: UUID
    status: AssessmentStatus
    total_score: int = Field(ge=0, le=25)
    percentage_score: int = Field(ge=0, le=100)
    completed_at: datetime


class AssessmentAnswerResponse(BaseModel):
    """One saved answer with its corresponding question details."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    question_id: UUID
    question_text: str
    question_order: int
    answer_score: int = Field(ge=0, le=5)
    answered_at: datetime


class AssessmentDetailResponse(BaseModel):
    """Detailed assessment response, including individual answers."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assessment_type: str
    status: AssessmentStatus
    total_score: int | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    answers: list[AssessmentAnswerResponse] = Field(
        default_factory=list
    )