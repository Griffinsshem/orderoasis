"""order idempotency key and customer/created index

Revision ID: c4f1b7a9d312
Revises: a7c3e91d5b20
Create Date: 2026-12-13
"""
from alembic import op
import sqlalchemy as sa

revision = "c4f1b7a9d312"
down_revision = "a7c3e91d5b20"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("orders", sa.Column("idempotency_key", sa.String(length=64), nullable=True))
    op.create_unique_constraint(
        "uq_orders_customer_idempotency_key", "orders", ["customer_id", "idempotency_key"]
    )
    op.create_index("ix_orders_customer_created", "orders", ["customer_id", "created_at"])


def downgrade():
    op.drop_index("ix_orders_customer_created", table_name="orders")
    op.drop_constraint("uq_orders_customer_idempotency_key", "orders", type_="unique")
    op.drop_column("orders", "idempotency_key")
