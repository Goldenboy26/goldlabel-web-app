"""Add user fields for authentication

Revision ID: a1b2c3d4e5f6
Revises: dd7780e3ca88
Create Date: 2025-01-21 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_user_fields'
down_revision: Union[str, Sequence[str], None] = 'dd7780e3ca88'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - add username, role, is_active, updated_at fields."""
    # Check if columns exist before adding (for safety)
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [col['name'] for col in inspector.get_columns('users')]
    dialect_name = conn.dialect.name
    
    # Rename password to hashed_password if it exists and new column doesn't
    if 'password' in columns and 'hashed_password' not in columns:
        op.alter_column('users', 'password', new_column_name='hashed_password')
    
    # Add username column if it doesn't exist
    if 'username' not in columns:
        op.add_column('users', sa.Column('username', sa.String(length=255), nullable=True))
        # Set default username from email for existing users (database-specific)
        if dialect_name == 'mssql':
            # SQL Server syntax
            op.execute("UPDATE users SET username = LEFT(email, CHARINDEX('@', email) - 1) WHERE username IS NULL")
        elif dialect_name == 'postgresql':
            # PostgreSQL syntax
            op.execute("UPDATE users SET username = split_part(email, '@', 1) WHERE username IS NULL")
        else:
            # Generic fallback (MySQL, SQLite, etc.)
            op.execute("UPDATE users SET username = SUBSTRING(email, 1, CHARINDEX('@', email) - 1) WHERE username IS NULL")
        # Now make it NOT NULL (SQL Server requires dropping index first)
        if dialect_name == 'mssql':
            # Drop index if it exists, alter column, then recreate index
            try:
                op.drop_index('ix_users_username', table_name='users')
            except:
                pass  # Index might not exist yet
            op.alter_column('users', 'username', nullable=False, type_=sa.String(length=255))
            op.create_index('ix_users_username', 'users', ['username'], unique=True)
        else:
            op.alter_column('users', 'username', nullable=False)
            op.create_index('ix_users_username', 'users', ['username'], unique=True)
    
    # Add role column if it doesn't exist
    if 'role' not in columns:
        op.add_column('users', sa.Column('role', sa.String(length=50), nullable=False, server_default='user'))
    
    # Add is_active column if it doesn't exist
    if 'is_active' not in columns:
        if dialect_name == 'mssql':
            # SQL Server uses bit type, default to 1 (true)
            op.add_column('users', sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('1')))
        else:
            op.add_column('users', sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'))
    
    # Add updated_at column if it doesn't exist
    if 'updated_at' not in columns:
        op.add_column('users', sa.Column('updated_at', sa.DateTime(), nullable=True))
    
    # Ensure email has index
    try:
        op.create_index('ix_users_email', 'users', ['email'], unique=True)
    except:
        pass  # Index might already exist


def downgrade() -> None:
    """Downgrade schema - remove added fields."""
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [col['name'] for col in inspector.get_columns('users')]
    
    # Remove added columns
    if 'updated_at' in columns:
        op.drop_column('users', 'updated_at')
    if 'is_active' in columns:
        op.drop_column('users', 'is_active')
    if 'role' in columns:
        op.drop_column('users', 'role')
    if 'username' in columns:
        op.drop_index('ix_users_username', table_name='users')
        op.drop_column('users', 'username')
    
    # Rename hashed_password back to password if needed
    if 'hashed_password' in columns and 'password' not in columns:
        op.alter_column('users', 'hashed_password', new_column_name='password')

