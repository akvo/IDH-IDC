"""add country job_role idh_business_unit and is_active columns

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-12-08 09:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlalchemy.dialects.postgresql as pg


# revision identifiers, used by Alembic.
revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("user_profile"):
        up_cols = {
            col["name"] for col in inspector.get_columns("user_profile")
        }
        if "countries" not in up_cols:
            op.add_column(
                "user_profile",
                sa.Column(
                    "countries",
                    pg.JSONB(astext_type=sa.Text()),
                    nullable=False,
                    server_default=sa.text("'[]'::jsonb"),
                ),
            )
        if "job_role" not in up_cols:
            op.add_column(
                "user_profile",
                sa.Column("job_role", sa.String(length=100), nullable=True),
            )
        if "idh_business_unit" not in up_cols:
            op.add_column(
                "user_profile",
                sa.Column(
                    "idh_business_unit", sa.String(length=125), nullable=True
                ),
            )

    for table_name in ("business_unit", "commodity"):
        if inspector.has_table(table_name):
            cols = {col["name"] for col in inspector.get_columns(table_name)}
            if "is_active" not in cols:
                op.add_column(
                    table_name,
                    sa.Column(
                        "is_active",
                        sa.Boolean(),
                        nullable=False,
                        server_default=sa.text("true"),
                    ),
                )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    for table_name in ("commodity", "business_unit"):
        if inspector.has_table(table_name):
            cols = {col["name"] for col in inspector.get_columns(table_name)}
            if "is_active" in cols:
                op.drop_column(table_name, "is_active")

    if inspector.has_table("user_profile"):
        up_cols = {
            col["name"] for col in inspector.get_columns("user_profile")
        }
        for col_name in ("idh_business_unit", "job_role", "countries"):
            if col_name in up_cols:
                op.drop_column("user_profile", col_name)
