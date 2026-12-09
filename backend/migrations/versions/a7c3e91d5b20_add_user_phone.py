"""add users.phone

Revision ID: a7c3e91d5b20
Revises: 0d2724e547e9
Create Date: 2026-12-09
"""
from alembic import op
import sqlalchemy as sa

revision = "a7c3e91d5b20"
down_revision = "0d2724e547e9"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("phone", sa.String(length=20), nullable=True))


def downgrade():
    op.drop_column("users", "phone")
