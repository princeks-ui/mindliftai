
"""create persisted facial and voice analysis results

Revision ID: c31f7a9e2d41
Revises: b745c073d12a
Create Date: 2026-11-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c31f7a9e2d41"
down_revision: Union[str, Sequence[str], None] = "b745c073d12a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    modality = postgresql.ENUM(
        "facial",
        "voice",
        name="emotion_modality",
        create_type=False,
    )

    modality.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "emotion_results",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("modality", modality, nullable=False),
        sa.Column("result_data", sa.JSON(), nullable=False),
        sa.Column("model_name", sa.String(length=160), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
    )

    op.create_index(
        "ix_emotion_results_user_id",
        "emotion_results",
        ["user_id"],
    )
    op.create_index(
        "ix_emotion_results_modality",
        "emotion_results",
        ["modality"],
    )
    op.create_index(
        "ix_emotion_results_user_modality_created",
        "emotion_results",
        ["user_id", "modality", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_emotion_results_user_modality_created",
        table_name="emotion_results",
    )
    op.drop_index(
        "ix_emotion_results_modality",
        table_name="emotion_results",
    )
    op.drop_index(
        "ix_emotion_results_user_id",
        table_name="emotion_results",
    )

    op.drop_table("emotion_results")

    postgresql.ENUM(
        name="emotion_modality",
    ).drop(op.get_bind(), checkfirst=True)
