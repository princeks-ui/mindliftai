
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class AssessmentQuestion(Base):
    __tablename__ = "assessment_questions"

    __table_args__ = (
        CheckConstraint(
            "min_score >= 0 AND min_score <= max_score AND max_score <= 5",
            name="ck_assessment_questions_score_range",
        ),
        CheckConstraint(
            "question_order >= 1",
            name="ck_assessment_questions_order_positive",
        ),
        Index(
            "uq_active_question_order",
            "assessment_type",
            "question_order",
            unique=True,
            postgresql_where=text("is_active = true"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    assessment_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    question_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    question_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    min_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    max_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    is_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    answers: Mapped[list["AssessmentAnswer"]] = relationship(
        "AssessmentAnswer",
        back_populates="question",
    )
