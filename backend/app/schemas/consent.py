from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ConsentType(str, Enum):
    WELLNESS_ASSESSMENT = "wellness_assessment"
    VOICE_ANALYSIS = "voice_analysis"
    FACIAL_ANALYSIS = "facial_analysis"
    AI_COMPANION = "ai_companion"


class ConsentUpdateRequest(BaseModel):
    """Request to grant a specific consent."""

    model_config = ConfigDict(
        extra="forbid",
    )

    consent_type: ConsentType


class ConsentResponse(BaseModel):
    """Current consent representation."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: UUID
    consent_type: ConsentType
    is_granted: bool
    policy_version: str
    granted_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime