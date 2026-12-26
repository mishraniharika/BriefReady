"""round3_links_approvals

Revision ID: a1b2c3d4e5f6
Revises: 71514927d86d
Create Date: 2026-12-26 21:45:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "71514927d86d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add clarification_links and approval_records tables."""
    op.create_table(
        "clarification_links",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("question_keys", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.Integer(), nullable=False),
        sa.Column("used_at", sa.Integer(), nullable=True),
        sa.Column("revoked", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_clarification_links_project_id"),
        "clarification_links",
        ["project_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_clarification_links_token_hash"),
        "clarification_links",
        ["token_hash"],
        unique=True,
    )

    op.create_table(
        "approval_records",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("actor_label", sa.String(length=120), nullable=False),
        sa.Column("assurance_level", sa.String(length=40), nullable=False),
        sa.Column("approved_at", sa.Integer(), nullable=False),
        sa.Column("invalidated_at", sa.Integer(), nullable=True),
        sa.Column("invalidated_reason", sa.String(length=200), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_approval_records_project_id"),
        "approval_records",
        ["project_id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop clarification_links and approval_records tables."""
    op.drop_index(
        op.f("ix_approval_records_project_id"), table_name="approval_records"
    )
    op.drop_table("approval_records")
    op.drop_index(
        op.f("ix_clarification_links_token_hash"), table_name="clarification_links"
    )
    op.drop_index(
        op.f("ix_clarification_links_project_id"), table_name="clarification_links"
    )
    op.drop_table("clarification_links")
