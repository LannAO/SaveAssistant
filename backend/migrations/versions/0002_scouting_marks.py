"""scouting marks (append-only labels on scouted players)

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scouting_marks",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("save_id", sa.String(length=32), nullable=False),
        sa.Column("player_id", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], name=op.f("fk_scouting_marks_player_id_players"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["save_id"], ["saves.id"], name=op.f("fk_scouting_marks_save_id_saves"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scouting_marks")),
    )
    with op.batch_alter_table("scouting_marks", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_scouting_marks_save_id"), ["save_id"], unique=False)
        batch_op.create_index("ix_scouting_marks_save_player", ["save_id", "player_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_table("scouting_marks")
