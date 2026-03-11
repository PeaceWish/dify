"""add enterprise permission extension

Revision ID: 20260311_enterprise
Revises: fecff1c3da27
Create Date: 2026-03-11 14:10:00.000000

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


def _is_pg(conn):
    return conn.dialect.name == "postgresql"


# revision identifiers, used by Alembic.
revision = '20260311_enterprise'
down_revision = 'fecff1c3da27'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # ### Create classification_levels table ###
    op.create_table(
        'classification_levels',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('level', sa.SmallInteger(), nullable=False),
        sa.Column('name', sa.String(64), nullable=False),
        sa.Column('description', sa.String(255), nullable=True),
        sa.Column('color', sa.String(16), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.PrimaryKeyConstraint('id', name='pk_classification_levels'),
        sa.UniqueConstraint('level', name='uq_classification_levels_level'),
        comment='Security classification levels'
    )
    op.create_index('idx_classification_levels_level', 'classification_levels', ['level'])

    # Insert default classification levels
    if _is_pg(conn):
        op.execute("""
            INSERT INTO classification_levels (id, level, name, description, color) VALUES
            ('confidential-10', 10, '机密', 'Confidential - Highest security classification', '#dc2626'),
            ('secret-20', 20, '秘密', 'Secret - High security classification', '#f59e0b'),
            ('internal-30', 30, '内部', 'Internal - Medium security classification', '#3b82f6'),
            ('unclassified-40', 40, '非密', 'Unclassified - Lowest security classification', '#10b981')
            ON CONFLICT (level) DO NOTHING
        """)
    else:
        from sqlalchemy import table, column
        from sqlalchemy.sql import insert
        classification_table = table('classification_levels',
            column('id', sa.String),
            column('level', sa.SmallInteger),
            column('name', sa.String),
            column('description', sa.String),
            column('color', sa.String)
        )
        op.execute(
            insert(classification_table).values([
                {'id': 'confidential-10', 'level': 10, 'name': '机密', 'description': 'Confidential - Highest security classification', 'color': '#dc2626'},
                {'id': 'secret-20', 'level': 20, 'name': '秘密', 'description': 'Secret - High security classification', 'color': '#f59e0b'},
                {'id': 'internal-30', 'level': 30, 'name': '内部', 'description': 'Internal - Medium security classification', 'color': '#3b82f6'},
                {'id': 'unclassified-40', 'level': 40, 'name': '非密', 'description': 'Unclassified - Lowest security classification', 'color': '#10b981'},
            ]).prefix_with("IGNORE")
        )

    # ### Create enterprise_departments table ###
    op.create_table(
        'enterprise_departments',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('parent_id', sa.String(36), nullable=True),
        sa.Column('name', sa.String(128), nullable=False),
        sa.Column('path', sa.String(512), nullable=False),
        sa.Column('level', sa.SmallInteger(), nullable=False, server_default='0'),
        sa.Column('sort_order', sa.SmallInteger(), nullable=False, server_default='0'),
        sa.Column('external_id', sa.String(128), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.ForeignKeyConstraint(['parent_id'], ['enterprise_departments.id'], name='fk_enterprise_departments_parent', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name='fk_enterprise_departments_tenant'),
        sa.PrimaryKeyConstraint('id', name='pk_enterprise_departments'),
        comment='Enterprise department hierarchy'
    )
    op.create_index('idx_enterprise_departments_tenant', 'enterprise_departments', ['tenant_id'])
    op.create_index('idx_enterprise_departments_parent', 'enterprise_departments', ['parent_id'])
    op.create_index('idx_enterprise_departments_path', 'enterprise_departments', ['path'])

    # ### Create enterprise_accounts table ###
    op.create_table(
        'enterprise_accounts',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('account_id', sa.String(36), nullable=False),
        sa.Column('username', sa.String(64), nullable=False),
        sa.Column('department_id', sa.String(36), nullable=True),
        sa.Column('classification_level', sa.SmallInteger(), nullable=False, server_default='30'),
        sa.Column('status', sa.String(16), nullable=False, server_default="'enabled'"),
        sa.Column('external_id', sa.String(128), nullable=True),
        sa.Column('synced_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint("status IN ('enabled', 'disabled')", name='check_enterprise_accounts_status'),
        sa.ForeignKeyConstraint(['account_id'], ['accounts.id'], name='fk_enterprise_accounts_account', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['department_id'], ['enterprise_departments.id'], name='fk_enterprise_accounts_department', ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name='pk_enterprise_accounts'),
        sa.UniqueConstraint('account_id', name='uq_enterprise_accounts_account'),
        sa.UniqueConstraint('username', name='uq_enterprise_accounts_username'),
        comment='Enterprise account extensions'
    )
    op.create_index('idx_enterprise_accounts_username', 'enterprise_accounts', ['username'])
    op.create_index('idx_enterprise_accounts_department', 'enterprise_accounts', ['department_id'])
    op.create_index('idx_enterprise_accounts_classification', 'enterprise_accounts', ['classification_level'])
    op.create_index('idx_enterprise_accounts_external_id', 'enterprise_accounts', ['external_id'])

    # ### Create enterprise_apps table ###
    op.create_table(
        'enterprise_apps',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('app_id', sa.String(36), nullable=False),
        sa.Column('scope', sa.String(32), nullable=False, server_default="'department'"),
        sa.Column('classification_level', sa.SmallInteger(), nullable=False, server_default='30'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint("scope IN ('department', 'company', 'public', 'specified')", name='check_enterprise_apps_scope'),
        sa.ForeignKeyConstraint(['app_id'], ['apps.id'], name='fk_enterprise_apps_app', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_enterprise_apps'),
        sa.UniqueConstraint('app_id', name='uq_enterprise_apps_app'),
        comment='Enterprise app extensions'
    )
    op.create_index('idx_enterprise_apps_classification', 'enterprise_apps', ['classification_level'])
    op.create_index('idx_enterprise_apps_scope', 'enterprise_apps', ['scope'])

    # ### Create enterprise_app_permissions table ###
    op.create_table(
        'enterprise_app_permissions',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('enterprise_app_id', sa.String(36), nullable=False),
        sa.Column('account_id', sa.String(36), nullable=True),
        sa.Column('department_id', sa.String(36), nullable=True),
        sa.Column('granted_by', sa.String(36), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint("(account_id IS NOT NULL AND department_id IS NULL) OR (account_id IS NULL AND department_id IS NOT NULL)", name='check_enterprise_app_permission_target'),
        sa.ForeignKeyConstraint(['enterprise_app_id'], ['enterprise_apps.id'], name='fk_enterprise_app_permissions_app', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['account_id'], ['accounts.id'], name='fk_enterprise_app_permissions_account', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['department_id'], ['enterprise_departments.id'], name='fk_enterprise_app_permissions_department', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['granted_by'], ['accounts.id'], name='fk_enterprise_app_permissions_granted_by', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_enterprise_app_permissions'),
        sa.UniqueConstraint('enterprise_app_id', 'account_id', 'department_id', name='unique_enterprise_app_permission'),
        comment='Enterprise app permission grants'
    )
    op.create_index('idx_enterprise_app_permissions_app', 'enterprise_app_permissions', ['enterprise_app_id'])
    op.create_index('idx_enterprise_app_permissions_account', 'enterprise_app_permissions', ['account_id'])
    op.create_index('idx_enterprise_app_permissions_department', 'enterprise_app_permissions', ['department_id'])

    # ### Create enterprise_datasets table ###
    op.create_table(
        'enterprise_datasets',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('dataset_id', sa.String(36), nullable=False),
        sa.Column('classification_level', sa.SmallInteger(), nullable=False, server_default='30'),
        sa.Column('calculated_level', sa.SmallInteger(), nullable=False, server_default='30'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id'], name='fk_enterprise_datasets_dataset', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_enterprise_datasets'),
        sa.UniqueConstraint('dataset_id', name='uq_enterprise_datasets_dataset'),
        comment='Enterprise dataset extensions'
    )
    op.create_index('idx_enterprise_datasets_classification', 'enterprise_datasets', ['classification_level'])

    # ### Create enterprise_documents table ###
    op.create_table(
        'enterprise_documents',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('document_id', sa.String(36), nullable=False),
        sa.Column('classification_level', sa.SmallInteger(), nullable=False, server_default='30'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP(0)') if _is_pg(conn) else sa.func.current_timestamp(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name='fk_enterprise_documents_document', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='pk_enterprise_documents'),
        sa.UniqueConstraint('document_id', name='uq_enterprise_documents_document'),
        comment='Enterprise document extensions'
    )
    op.create_index('idx_enterprise_documents_classification', 'enterprise_documents', ['classification_level'])


def downgrade():
    # ### Drop enterprise tables in reverse order ###
    op.drop_table('enterprise_documents')
    op.drop_table('enterprise_datasets')
    op.drop_table('enterprise_app_permissions')
    op.drop_table('enterprise_apps')
    op.drop_table('enterprise_accounts')
    op.drop_table('enterprise_departments')
    op.drop_table('classification_levels')
