"""add SaaS plans subscriptions and usage"""
from alembic import op
import sqlalchemy as sa
revision='e3f4a5b6c7d8'
down_revision='d2e3f4a5b6c7'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('saas_plans', sa.Column('id',sa.Integer(),primary_key=True),sa.Column('code',sa.String(40),nullable=False),sa.Column('name',sa.String(80),nullable=False),sa.Column('description',sa.String(300)),sa.Column('monthly_price',sa.Numeric(12,2),nullable=False,server_default='0'),sa.Column('max_users',sa.Integer(),nullable=False,server_default='5'),sa.Column('max_employees',sa.Integer(),nullable=False,server_default='50'),sa.Column('max_production_records_month',sa.Integer(),nullable=False,server_default='5000'),sa.Column('max_storage_mb',sa.Integer(),nullable=False,server_default='500'),sa.Column('trial_days',sa.Integer(),nullable=False,server_default='14'),sa.Column('is_active',sa.Boolean(),nullable=False,server_default=sa.true()),sa.Column('features_json',sa.String(4000),nullable=False,server_default='[]'),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index('ix_saas_plans_code','saas_plans',['code'],unique=True)
    op.create_table('subscriptions', sa.Column('id',sa.Integer(),primary_key=True),sa.Column('tenant_id',sa.Integer(),sa.ForeignKey('tenants.id',ondelete='CASCADE'),nullable=False),sa.Column('plan_id',sa.Integer(),sa.ForeignKey('saas_plans.id',ondelete='RESTRICT'),nullable=False),sa.Column('status',sa.String(30),nullable=False,server_default='trial'),sa.Column('started_on',sa.Date(),nullable=False),sa.Column('trial_ends_on',sa.Date()),sa.Column('current_period_start',sa.Date(),nullable=False),sa.Column('current_period_end',sa.Date(),nullable=False),sa.Column('canceled_at',sa.DateTime(timezone=True)),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),sa.UniqueConstraint('tenant_id',name='uq_subscription_tenant'))
    op.create_index('ix_subscriptions_tenant_id','subscriptions',['tenant_id'])
    op.create_table('usage_counters',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('tenant_id',sa.Integer(),sa.ForeignKey('tenants.id',ondelete='CASCADE'),nullable=False),sa.Column('period_start',sa.Date(),nullable=False),sa.Column('period_end',sa.Date(),nullable=False),sa.Column('metric',sa.String(50),nullable=False),sa.Column('quantity',sa.Integer(),nullable=False,server_default='0'),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),sa.UniqueConstraint('tenant_id','period_start','metric',name='uq_usage_tenant_period_metric'))
    op.create_index('ix_usage_counters_tenant_id','usage_counters',['tenant_id'])
    conn=op.get_bind()
    for code,name,users,employees,prod,storage,trial,features in [
        ('starter','Starter',5,50,5000,500,14,'["dashboard","parties","labour","production","inventory","sales","purchases","expenses","reports"]'),
        ('professional','Professional',15,250,25000,5000,14,'["dashboard","parties","labour","production","inventory","sales","purchases","expenses","reports","payroll","accounting","advanced_reports","multi_user_roles"]'),
        ('enterprise','Enterprise',100,2000,250000,50000,30,'["dashboard","parties","labour","production","inventory","sales","purchases","expenses","reports","payroll","accounting","advanced_reports","multi_user_roles","api","audit_log","priority_support"]')]:
        conn.execute(sa.text('INSERT INTO saas_plans (code,name,max_users,max_employees,max_production_records_month,max_storage_mb,trial_days,features_json) VALUES (:c,:n,:u,:e,:p,:s,:t,:f)'),dict(c=code,n=name,u=users,e=employees,p=prod,s=storage,t=trial,f=features))
    conn.execute(sa.text("INSERT INTO subscriptions (tenant_id,plan_id,status,started_on,trial_ends_on,current_period_start,current_period_end) SELECT t.id,p.id,'trial',CURRENT_DATE,CURRENT_DATE + p.trial_days,CURRENT_DATE,CURRENT_DATE + 30 FROM tenants t JOIN saas_plans p ON p.code='starter' ON CONFLICT (tenant_id) DO NOTHING"))

def downgrade():
    op.drop_index('ix_usage_counters_tenant_id',table_name='usage_counters'); op.drop_table('usage_counters')
    op.drop_index('ix_subscriptions_tenant_id',table_name='subscriptions'); op.drop_table('subscriptions')
    op.drop_index('ix_saas_plans_code',table_name='saas_plans'); op.drop_table('saas_plans')
