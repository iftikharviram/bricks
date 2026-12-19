"""add labour_payments and sale_items tables

Revision ID: 1f242d527b93
Revises: cfe50af36bf9
Create Date: 2026-08-31 16:15:07.840612

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1f242d527b93'
down_revision: Union[str, Sequence[str], None] = 'cfe50af36bf9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('labour_payments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('labourer_id', sa.Integer(), nullable=False),
    sa.Column('party_id', sa.Integer(), nullable=False),
    sa.Column('settlement_id', sa.Integer(), nullable=True),
    sa.Column('amount', sa.Numeric(precision=16, scale=2), nullable=False),
    sa.Column('payment_date', sa.Date(), nullable=False),
    sa.Column('payment_method', sa.String(length=30), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['labourer_id'], ['labourers.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['party_id'], ['parties.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['settlement_id'], ['labour_settlements.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_labour_payments_labourer_id'), 'labour_payments', ['labourer_id'], unique=False)
    op.create_index(op.f('ix_labour_payments_party_id'), 'labour_payments', ['party_id'], unique=False)
    op.create_index(op.f('ix_labour_payments_payment_date'), 'labour_payments', ['payment_date'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_labour_payments_payment_date'), table_name='labour_payments')
    op.drop_index(op.f('ix_labour_payments_party_id'), table_name='labour_payments')
    op.drop_index(op.f('ix_labour_payments_labourer_id'), table_name='labour_payments')
    op.drop_table('labour_payments')
