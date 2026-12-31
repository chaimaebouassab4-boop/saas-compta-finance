"""add rejection reason

Revision ID: 0002_module3
Revises: 0001_module3
Create Date: 2026-12-31 21:24:13.733082
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



revision: str = '0002_module3'
down_revision: Union[str, Sequence[str], None] = '0001_module3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("m3_invoices", sa.Column("rejection_reason", sa.Text(), nullable=False, server_default=""))


def downgrade() -> None:
    op.drop_column("m3_invoices", "rejection_reason")
