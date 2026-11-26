from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

Score = Annotated[float, Field(ge=0, le=1)]


class FacialResultCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    signals: dict[str, Score] = Field(min_length=1, max_length=30)
    model_name: str = Field(default="MediaPipe Face Landmarker", min_length=1, max_length=160)

    @field_validator("signals")
    @classmethod
    def validate_signal_names(cls, value: dict[str, float]):
        if any(not key.strip() or len(key) > 80 for key in value):
            raise ValueError("Signal names must contain 1 to 80 characters.")
        return value


class VoicePrediction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(min_length=1, max_length=80)
    score: Score


class VoiceResultCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    predictions: list[VoicePrediction] = Field(min_length=1, max_length=10)
    model_name: str = Field(default="Speech Emotion Classification ONNX", min_length=1, max_length=160)


class EmotionResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    modality: str
    result_data: dict
    model_name: str
    created_at: datetime


class EmotionResultDashboardResponse(BaseModel):
    facial: EmotionResultResponse | None
    voice: EmotionResultResponse | None
