
from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ConsentType(str, Enum):
    WELLNESS_ASSESSMENT = "wellness_assessment"
    VOICE_ANALYSIS = "voice_analysis"
    FACIAL_ANALYSIS = "facial_analysis"
    AI_COMPANION = "ai_companion"


class Consent(Base):
    __tablename__ = "consents"

    __table_args__ = (
        CheckConstraint(
            """
            (is_granted = TRUE
                AND granted_at IS NOT NULL
                AND revoked_at IS NULL)
            OR
            (is_granted = FALSE
                AND granted_at IS NULL
                AND revoked_at IS NOT NULL)
            """,
            name="ck_consents_timestamp_consistency",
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

    consent_type: Mapped[ConsentType] = mapped_column(
        SQLEnum(
            ConsentType,
            name="consent_type",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
    )

    is_granted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    policy_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    granted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="consents",
    )
