
from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class AssessmentStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    EXPIRED = "expired"


class Assessment(Base):
    __tablename__ = "assessments"

    __table_args__ = (
        CheckConstraint(
            "total_score IS NULL OR (total_score >= 0 AND total_score <= 25)",
            name="ck_assessments_total_score_range",
        ),
        CheckConstraint(
            """
            (status = 'completed'
                AND total_score IS NOT NULL
                AND completed_at IS NOT NULL)
            OR
            (status IN ('in_progress', 'expired')
                AND total_score IS NULL
                AND completed_at IS NULL)
            """,
            name="ck_assessments_completion_consistency",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    assessment_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    status: Mapped[AssessmentStatus] = mapped_column(
        SQLEnum(
            AssessmentStatus,
            name="assessment_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=AssessmentStatus.IN_PROGRESS,
    )

    total_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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

    user: Mapped["User"] = relationship(
        "User",
        back_populates="assessments",
    )

    answers: Mapped[list["AssessmentAnswer"]] = relationship(
        "AssessmentAnswer",
        back_populates="assessment",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    risk_result: Mapped["RiskResult | None"] = relationship(
        "RiskResult",
        back_populates="assessment",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
