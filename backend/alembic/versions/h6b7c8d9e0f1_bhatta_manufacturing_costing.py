"""add bhatta manufacturing costing and WIP accounting"""
from alembic import op
import sqlalchemy as sa

revision = 'h6b7c8d9e0f1'
down_revision = 'g5a6b7c8d9e0'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('bhatta_batches', sa.Column('production_circle_id', sa.Integer(), nullable=True))
    op.add_column('bhatta_batches', sa.Column('input_cost', sa.Numeric(16, 2), nullable=False, server_default='0'))
    op.add_column('bhatta_batches', sa.Column('manufacturing_cost', sa.Numeric(16, 2), nullable=False, server_default='0'))
    op.add_column('bhatta_batches', sa.Column('total_cost', sa.Numeric(16, 2), nullable=False, server_default='0'))
    op.add_column('bhatta_batches', sa.Column('output_unit_cost', sa.Numeric(16, 4), nullable=False, server_default='0'))
    op.alter_column('inventory_items', 'average_cost', type_=sa.Numeric(16, 4), existing_type=sa.Numeric(16, 2), existing_nullable=False)
    op.alter_column('stock_movements', 'unit_cost', type_=sa.Numeric(16, 4), existing_type=sa.Numeric(16, 2), existing_nullable=False)
    op.create_foreign_key('fk_bhatta_batch_production_circle', 'bhatta_batches', 'production_circles', ['production_circle_id'], ['id'], ondelete='RESTRICT')
    op.create_unique_constraint('uq_bhatta_batch_tenant_number', 'bhatta_batches', ['tenant_id', 'batch_number'])
    op.create_unique_constraint('uq_bhatta_batch_tenant_circle', 'bhatta_batches', ['tenant_id', 'production_circle_id'])
    op.drop_constraint('uq_bhatta_batch_number', 'bhatta_batches', type_='unique')

    op.create_table(
        'bhatta_batch_cost_allocations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('bhatta_batch_id', sa.Integer(), nullable=False),
        sa.Column('journal_entry_id', sa.Integer(), nullable=False),
        sa.Column('allocated_amount', sa.Numeric(16, 2), nullable=False),
        sa.Column('cost_category', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['bhatta_batch_id'], ['bhatta_batches.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['journal_entry_id'], ['journal_entries.id'], ondelete='RESTRICT'),
        sa.UniqueConstraint('tenant_id', 'journal_entry_id', name='uq_bhatta_cost_alloc_tenant_journal'),
    )
    op.create_index('ix_bhatta_batch_cost_allocations_bhatta_batch_id', 'bhatta_batch_cost_allocations', ['bhatta_batch_id'])
    op.create_index('ix_bhatta_batch_cost_allocations_journal_entry_id', 'bhatta_batch_cost_allocations', ['journal_entry_id'])

    # Add the WIP account for every existing tenant. created_at is NOT NULL
    # without a server default, so provide it explicitly.
    op.execute("""
        INSERT INTO accounts (tenant_id, code, name, account_type, is_system, is_active, created_at)
        SELECT t.id, '1350', 'Bhatta Work in Process', 'asset', TRUE, TRUE, CURRENT_TIMESTAMP
        FROM tenants t
        WHERE NOT EXISTS (
            SELECT 1 FROM accounts a WHERE a.tenant_id=t.id AND a.code='1350'
        )
    """)
    op.execute("""
        UPDATE accounts child
        SET parent_id = parent.id
        FROM accounts parent
        WHERE child.code='1350' AND parent.code='1000' AND child.tenant_id=parent.tenant_id
    """)

    for col in ('input_cost', 'manufacturing_cost', 'total_cost', 'output_unit_cost'):
        op.alter_column('bhatta_batches', col, server_default=None)


def downgrade():
    op.drop_index('ix_bhatta_batch_cost_allocations_journal_entry_id', table_name='bhatta_batch_cost_allocations')
    op.drop_index('ix_bhatta_batch_cost_allocations_bhatta_batch_id', table_name='bhatta_batch_cost_allocations')
    op.drop_table('bhatta_batch_cost_allocations')
    op.drop_constraint('uq_bhatta_batch_tenant_circle', 'bhatta_batches', type_='unique')
    op.drop_constraint('uq_bhatta_batch_tenant_number', 'bhatta_batches', type_='unique')
    op.create_unique_constraint('uq_bhatta_batch_number', 'bhatta_batches', ['batch_number'])
    op.drop_constraint('fk_bhatta_batch_production_circle', 'bhatta_batches', type_='foreignkey')
    op.alter_column('stock_movements', 'unit_cost', type_=sa.Numeric(16, 2), existing_type=sa.Numeric(16, 4), existing_nullable=False)
    op.alter_column('inventory_items', 'average_cost', type_=sa.Numeric(16, 2), existing_type=sa.Numeric(16, 4), existing_nullable=False)
    op.drop_column('bhatta_batches', 'output_unit_cost')
    op.drop_column('bhatta_batches', 'total_cost')
    op.drop_column('bhatta_batches', 'manufacturing_cost')
    op.drop_column('bhatta_batches', 'input_cost')
    op.drop_column('bhatta_batches', 'production_circle_id')
