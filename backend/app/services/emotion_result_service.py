from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.consent import ConsentType
from app.models.emotion_result import EmotionModality
from app.repositories.consent_repository import ConsentRepository
from app.repositories.emotion_result_repository import EmotionResultRepository


class EmotionResultService:
    CONSENT_BY_MODALITY = {
        EmotionModality.FACIAL: ConsentType.FACIAL_ANALYSIS,
        EmotionModality.VOICE: ConsentType.VOICE_ANALYSIS,
    }

    @classmethod
    async def save(
        cls,
        session: AsyncSession,
        *,
        user_id: UUID,
        modality: EmotionModality,
        result_data: dict,
        model_name: str,
    ):
        consent = await ConsentRepository.get_latest(
            session,
            user_id=user_id,
            consent_type=cls.CONSENT_BY_MODALITY[modality],
        )
        if consent is None or not consent.is_granted:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Active {modality.value} analysis consent is required.",
            )
        return await EmotionResultRepository.create(
            session,
            user_id=user_id,
            modality=modality,
            result_data=result_data,
            model_name=model_name,
        )

    @staticmethod
    async def dashboard(session: AsyncSession, *, user_id: UUID):
        facial = await EmotionResultRepository.latest(
            session, user_id=user_id, modality=EmotionModality.FACIAL
        )
        voice = await EmotionResultRepository.latest(
            session, user_id=user_id, modality=EmotionModality.VOICE
        )
        return {"facial": facial, "voice": voice}

    @staticmethod
    async def history(session: AsyncSession, *, user_id: UUID, limit: int = 20):
        return await EmotionResultRepository.history(
            session, user_id=user_id, limit=limit
        )
