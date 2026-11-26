"""create user profiles

Revision ID: 7130a8b98856
Revises: de631620cdb5
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "7130a8b98856"
down_revision: Union[str, Sequence[str], None] = "de631620cdb5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the profiles table."""

    op.create_table(
        "profiles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "full_name",
            sa.String(length=100),
            nullable=False,
        ),
        sa.Column(
            "university_name",
            sa.String(length=200),
            nullable=True,
        ),
        sa.Column(
            "course",
            sa.String(length=150),
            nullable=True,
        ),
        sa.Column(
            "year_of_study",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )

    op.create_index(
        "ix_profiles_user_id",
        "profiles",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove the profiles table."""

    op.drop_index(
        "ix_profiles_user_id",
        table_name="profiles",
    )

    op.drop_table("profiles")