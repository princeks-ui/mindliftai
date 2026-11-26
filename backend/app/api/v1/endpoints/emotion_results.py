from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.models.emotion_result import EmotionModality
from app.models.user import User
from app.schemas.emotion_result import (
    EmotionResultDashboardResponse,
    EmotionResultResponse,
    FacialResultCreate,
    VoiceResultCreate,
)
from app.services.emotion_result_service import EmotionResultService

router = APIRouter(prefix="/emotion-results", tags=["Emotion Analysis Results"])


@router.post("/facial", response_model=EmotionResultResponse, status_code=status.HTTP_201_CREATED)
async def save_facial_result(
    payload: FacialResultCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await EmotionResultService.save(
        session,
        user_id=current_user.id,
        modality=EmotionModality.FACIAL,
        result_data={"signals": payload.signals},
        model_name=payload.model_name,
    )


@router.post("/voice", response_model=EmotionResultResponse, status_code=status.HTTP_201_CREATED)
async def save_voice_result(
    payload: VoiceResultCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await EmotionResultService.save(
        session,
        user_id=current_user.id,
        modality=EmotionModality.VOICE,
        result_data={"predictions": [item.model_dump() for item in payload.predictions]},
        model_name=payload.model_name,
    )


@router.get("/dashboard", response_model=EmotionResultDashboardResponse)
async def get_dashboard_results(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await EmotionResultService.dashboard(session, user_id=current_user.id)


@router.get("/history", response_model=list[EmotionResultResponse])
async def get_emotion_history(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await EmotionResultService.history(
        session, user_id=current_user.id, limit=limit
    )
