import asyncio
import logging
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import AsyncSessionLocal
from app.models.assessment_question import AssessmentQuestion

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ASSESSMENT_TYPE = "student_wellbeing"

# WHO-5 English questionnaire.
# Responses refer to the previous two weeks.
# Preserve the official instrument wording and attribution.
WHO5_QUESTIONS = [
    {
        "question_order": 1,
        "question_text": (
            "I have felt cheerful and in good spirits."
        ),
    },
    {
        "question_order": 2,
        "question_text": (
            "I have felt calm and relaxed."
        ),
    },
    {
        "question_order": 3,
        "question_text": (
            "I have felt active and vigorous."
        ),
    },
    {
        "question_order": 4,
        "question_text": (
            "I woke up feeling fresh and rested."
        ),
    },
    {
        "question_order": 5,
        "question_text": (
            "My daily life has been filled with things that interest me."
        ),
    },
]


async def seed_questions() -> None:
    async with AsyncSessionLocal() as session:
        try:
            inserted = 0
            existing = 0

            for item in WHO5_QUESTIONS:
                statement = select(AssessmentQuestion).where(
                    AssessmentQuestion.assessment_type == ASSESSMENT_TYPE,
                    AssessmentQuestion.question_order
                    == item["question_order"],
                )

                result = await session.execute(statement)
                question = result.scalar_one_or_none()

                if question:
                    # Do not overwrite existing questions automatically.
                    existing += 1
                    continue

                question = AssessmentQuestion(
                    assessment_type=ASSESSMENT_TYPE,
                    question_text=item["question_text"],
                    question_order=item["question_order"],
                    min_score=0,
                    max_score=5,
                    is_required=True,
                    is_active=True,
                )

                session.add(question)
                inserted += 1

            await session.commit()

            logger.info("WHO-5 seeding completed.")
            logger.info("Questions inserted: %s", inserted)
            logger.info("Questions already present: %s", existing)

        except Exception:
            await session.rollback()
            logger.exception("WHO-5 seeding failed; transaction rolled back.")
            raise


if __name__ == "__main__":
    asyncio.run(seed_questions())