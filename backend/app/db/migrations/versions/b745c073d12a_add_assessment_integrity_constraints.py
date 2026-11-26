
"""add assessment integrity constraints

Revision ID: b745c073d12a
Revises: 1a3fb5f1f654
Create Date: 2026-11-24 22:46:01.696766
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b745c073d12a"
down_revision: Union[str, Sequence[str], None] = "1a3fb5f1f654"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Assessment answers: one answer per question per assessment.
    op.create_unique_constraint(
        "uq_assessment_answer_question",
        "assessment_answers",
        ["assessment_id", "question_id"],
    )

    op.create_check_constraint(
        "ck_assessment_answers_score_range",
        "assessment_answers",
        "answer_score >= 0 AND answer_score <= 5",
    )

    # Assessment question validation.
    op.create_check_constraint(
        "ck_assessment_questions_score_range",
        "assessment_questions",
        "min_score >= 0 AND max_score <= 5 AND min_score <= max_score",
    )

    op.create_check_constraint(
        "ck_assessment_questions_positive_order",
        "assessment_questions",
        "question_order > 0",
    )

    # One active question per order within an assessment type.
    # IF NOT EXISTS handles the manually-created index on an existing DB.
    op.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS uq_active_question_order
        ON assessment_questions (assessment_type, question_order)
        WHERE is_active = TRUE
    """)

    # Assessment score and completion-state validation.
    op.create_check_constraint(
        "ck_assessments_total_score_range",
        "assessments",
        "total_score IS NULL OR (total_score >= 0 AND total_score <= 25)",
    )

    op.create_check_constraint(
        "ck_assessments_status_completed_at",
        "assessments",
        """
        (status = 'completed' AND completed_at IS NOT NULL)
        OR
        (status IN ('in_progress', 'expired') AND completed_at IS NULL)
        """,
    )

    # Consent grant/revoke timestamp consistency.
    op.create_check_constraint(
        "ck_consents_timestamp_consistency",
        "consents",
        """
        (is_granted = TRUE
            AND granted_at IS NOT NULL
            AND revoked_at IS NULL)
        OR
        (is_granted = FALSE
            AND granted_at IS NULL
            AND revoked_at IS NOT NULL)
        """,
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_consents_timestamp_consistency",
        "consents",
        type_="check",
    )

    op.drop_constraint(
        "ck_assessments_status_completed_at",
        "assessments",
        type_="check",
    )

    op.drop_constraint(
        "ck_assessments_total_score_range",
        "assessments",
        type_="check",
    )

    op.execute("DROP INDEX IF EXISTS uq_active_question_order")

    op.drop_constraint(
        "ck_assessment_questions_positive_order",
        "assessment_questions",
        type_="check",
    )

    op.drop_constraint(
        "ck_assessment_questions_score_range",
        "assessment_questions",
        type_="check",
    )

    op.drop_constraint(
        "ck_assessment_answers_score_range",
        "assessment_answers",
        type_="check",
    )

    op.drop_constraint(
        "uq_assessment_answer_question",
        "assessment_answers",
        type_="unique",
    )
