"""add payment_method to transaction

Revision ID: 9b1c2d3e4f5a
Revises: 465c0b53d6d4
Create Date: 2026-05-20 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '9b1c2d3e4f5a'
down_revision = '465c0b53d6d4'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('Transaction', schema=None) as batch_op:
        batch_op.add_column(sa.Column('payment_method', sa.String(length=50), nullable=True))


def downgrade():
    with op.batch_alter_table('Transaction', schema=None) as batch_op:
        batch_op.drop_column('payment_method')
