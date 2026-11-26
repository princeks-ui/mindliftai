from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emotion_result import EmotionModality, EmotionResult


class EmotionResultRepository:
    @staticmethod
    async def create(
        session: AsyncSession,
        *,
        user_id: UUID,
        modality: EmotionModality,
        result_data: dict,
        model_name: str,
    ) -> EmotionResult:
        record = EmotionResult(
            user_id=user_id,
            modality=modality,
            result_data=result_data,
            model_name=model_name,
        )
        session.add(record)
        await session.commit()
        await session.refresh(record)
        return record

    @staticmethod
    async def latest(
        session: AsyncSession, *, user_id: UUID, modality: EmotionModality
    ) -> EmotionResult | None:
        result = await session.execute(
            select(EmotionResult)
            .where(
                EmotionResult.user_id == user_id,
                EmotionResult.modality == modality,
            )
            .order_by(desc(EmotionResult.created_at), desc(EmotionResult.id))
            .limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def history(
        session: AsyncSession, *, user_id: UUID, limit: int = 20
    ) -> list[EmotionResult]:
        result = await session.execute(
            select(EmotionResult)
            .where(EmotionResult.user_id == user_id)
            .order_by(desc(EmotionResult.created_at), desc(EmotionResult.id))
            .limit(limit)
        )
        return list(result.scalars().all())
