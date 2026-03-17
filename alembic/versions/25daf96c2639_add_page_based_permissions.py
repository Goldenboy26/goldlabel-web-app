"""add_page_based_permissions

Revision ID: 25daf96c2639
Revises: add_user_fields
Create Date: 2025-12-25 00:31:14.870561

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '25daf96c2639'
down_revision: Union[str, Sequence[str], None] = 'add_user_fields'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - create pages and user_page_permissions tables."""
    # Create pages table
    op.create_table(
        'pages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('path', sa.String(length=255), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('icon', sa.String(length=100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_pages_id'), 'pages', ['id'], unique=False)
    op.create_index(op.f('ix_pages_path'), 'pages', ['path'], unique=True)
    
    # Create user_page_permissions association table
    op.create_table(
        'user_page_permissions',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('page_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['page_id'], ['pages.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'page_id')
    )
    
    # Insert initial pages
    pages_table = sa.table(
        'pages',
        sa.column('path', sa.String),
        sa.column('name', sa.String),
        sa.column('description', sa.String),
        sa.column('icon', sa.String),
        sa.column('is_active', sa.Boolean),
        sa.column('created_at', sa.DateTime)
    )
    
    from datetime import datetime
    now = datetime.utcnow()
    
    op.bulk_insert(pages_table, [
        {'path': '/dashboard', 'name': 'Dashboard', 'description': 'Main dashboard page', 'icon': 'fas fa-tachometer-alt', 'is_active': True, 'created_at': now},
        {'path': '/converter', 'name': 'Converter', 'description': 'File converter page', 'icon': 'fas fa-exchange-alt', 'is_active': True, 'created_at': now},
        {'path': '/sap', 'name': 'SAP Integration', 'description': 'SAP B1 Service Layer integration', 'icon': 'fas fa-database', 'is_active': True, 'created_at': now},
        {'path': '/page1', 'name': 'Page 1', 'description': 'Page 1', 'icon': 'fas fa-file', 'is_active': True, 'created_at': now},
        {'path': '/page2', 'name': 'Page 2', 'description': 'Page 2', 'icon': 'fas fa-file', 'is_active': True, 'created_at': now},
    ])
    
    # Assign default pages to users based on role
    # Get page IDs (they will be 1, 2, 3, 4, 5 in order)
    # Dashboard = 1, Converter = 2, SAP = 3, Page1 = 4, Page2 = 5
    
    # Create permissions table reference
    permissions_table = sa.table(
        'user_page_permissions',
        sa.column('user_id', sa.Integer),
        sa.column('page_id', sa.Integer),
        sa.column('created_at', sa.DateTime)
    )
    
    # Assign default pages to users based on role
    # Note: This will assign pages to existing users
    # New users will get default pages via registration handler
    conn = op.get_bind()
    dialect_name = conn.dialect.name
    
    # Get current timestamp function based on database
    if dialect_name == 'mssql':
        now_func = 'GETDATE()'
    elif dialect_name == 'postgresql':
        now_func = 'NOW()'
    else:
        now_func = "datetime('now')"
    
    # Assign Dashboard to all users (page_id = 1)
    # Note: Pages are inserted in order: Dashboard=1, Converter=2, SAP=3, Page1=4, Page2=5
    try:
        op.execute(f"""
            INSERT INTO user_page_permissions (user_id, page_id, created_at)
            SELECT u.id, 1, {now_func}
            FROM users u
            WHERE NOT EXISTS (
                SELECT 1 FROM user_page_permissions upp 
                WHERE upp.user_id = u.id AND upp.page_id = 1
            )
        """)
    except Exception:
        pass  # May fail if no users exist yet
    
    # Assign Converter to managers and admins (page_id = 2)
    try:
        op.execute(f"""
            INSERT INTO user_page_permissions (user_id, page_id, created_at)
            SELECT u.id, 2, {now_func}
            FROM users u
            WHERE u.role IN ('manager', 'admin')
            AND NOT EXISTS (
                SELECT 1 FROM user_page_permissions upp 
                WHERE upp.user_id = u.id AND upp.page_id = 2
            )
        """)
    except Exception:
        pass  # May fail if no managers/admins exist yet


def downgrade() -> None:
    """Downgrade schema - drop pages and permissions tables."""
    op.drop_table('user_page_permissions')
    op.drop_index(op.f('ix_pages_path'), table_name='pages')
    op.drop_index(op.f('ix_pages_id'), table_name='pages')
    op.drop_table('pages')
