"""create profile_dropdown_option table

Revision ID: f6a7b8c9d0e1
Revises: e5f6a1b2c3d4
Create Date: 2026-12-08 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f6a7b8c9d0e1"
down_revision: Union[str, None] = "e5f6a1b2c3d4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    table_existed = inspector.has_table("profile_dropdown_option")
    if not table_existed:
        op.create_table(
            "profile_dropdown_option",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("category", sa.String(length=50), nullable=False),
            sa.Column("csv_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=125), nullable=False),
            sa.Column(
                "order_index",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("0"),
            ),
            sa.Column(
                "is_active",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("true"),
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "category",
                "csv_id",
                name="uq_profile_dropdown_category_csv_id",
            ),
            sa.UniqueConstraint(
                "category",
                "name",
                name="uq_profile_dropdown_category_name",
            ),
        )

    existing_indexes = (
        {
            idx["name"]
            for idx in inspector.get_indexes("profile_dropdown_option")
        }
        if table_existed
        else set()
    )
    idx_name = op.f("ix_profile_dropdown_option_category")
    if idx_name not in existing_indexes:
        op.create_index(
            idx_name,
            "profile_dropdown_option",
            ["category"],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("profile_dropdown_option"):
        return
    existing_indexes = {
        idx["name"]
        for idx in inspector.get_indexes("profile_dropdown_option")
    }
    idx_name = op.f("ix_profile_dropdown_option_category")
    if idx_name in existing_indexes:
        op.drop_index(idx_name, table_name="profile_dropdown_option")
    op.drop_table("profile_dropdown_option")
