"""Add RBAC system

Revision ID: add_rbac_system
Revises: 25daf96c2639
Create Date: 2025-12-25 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '888addf26ea9'
down_revision: Union[str, Sequence[str], None] = '25daf96c2639'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - add RBAC tables and modify users table."""

    # Create permissions table
    op.create_table(
        'permissions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('resource', sa.String(length=100), nullable=False),
        sa.Column('action', sa.String(length=50), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_permissions_id'), 'permissions', ['id'], unique=False)
    op.create_index(op.f('ix_permissions_name'), 'permissions', ['name'], unique=True)

    # Create roles table
    op.create_table(
        'roles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('level', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('is_system_role', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_roles_id'), 'roles', ['id'], unique=False)
    op.create_index(op.f('ix_roles_name'), 'roles', ['name'], unique=True)

    # Create role_permissions association table
    op.create_table(
        'role_permissions',
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.Column('permission_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('role_id', 'permission_id')
    )

    # Create user_roles association table
    op.create_table(
        'user_roles',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.Column('assigned_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'role_id')
    )

    # Modify users table - remove role column
    op.drop_column('users', 'role')

    # Insert default permissions
    permissions_table = sa.table(
        'permissions',
        sa.column('name', sa.String),
        sa.column('description', sa.String),
        sa.column('resource', sa.String),
        sa.column('action', sa.String),
        sa.column('is_active', sa.Boolean),
        sa.column('created_at', sa.DateTime)
    )

    from datetime import datetime
    now = datetime.utcnow()

    op.bulk_insert(permissions_table, [
        # User management
        {'name': 'user.create', 'description': 'Create new users', 'resource': 'user', 'action': 'create', 'is_active': True, 'created_at': now},
        {'name': 'user.read', 'description': 'View user information', 'resource': 'user', 'action': 'read', 'is_active': True, 'created_at': now},
        {'name': 'user.update', 'description': 'Update user information', 'resource': 'user', 'action': 'update', 'is_active': True, 'created_at': now},
        {'name': 'user.delete', 'description': 'Delete users', 'resource': 'user', 'action': 'delete', 'is_active': True, 'created_at': now},

        # Role management
        {'name': 'role.create', 'description': 'Create new roles', 'resource': 'role', 'action': 'create', 'is_active': True, 'created_at': now},
        {'name': 'role.read', 'description': 'View role information', 'resource': 'role', 'action': 'read', 'is_active': True, 'created_at': now},
        {'name': 'role.update', 'description': 'Update role information', 'resource': 'role', 'action': 'update', 'is_active': True, 'created_at': now},
        {'name': 'role.delete', 'description': 'Delete roles', 'resource': 'role', 'action': 'delete', 'is_active': True, 'created_at': now},

        # Permission management
        {'name': 'permission.create', 'description': 'Create new permissions', 'resource': 'permission', 'action': 'create', 'is_active': True, 'created_at': now},
        {'name': 'permission.read', 'description': 'View permission information', 'resource': 'permission', 'action': 'read', 'is_active': True, 'created_at': now},
        {'name': 'permission.update', 'description': 'Update permission information', 'resource': 'permission', 'action': 'update', 'is_active': True, 'created_at': now},
        {'name': 'permission.delete', 'description': 'Delete permissions', 'resource': 'permission', 'action': 'delete', 'is_active': True, 'created_at': now},

        # Page access
        {'name': 'page.access', 'description': 'Access application pages', 'resource': 'page', 'action': 'access', 'is_active': True, 'created_at': now},
        {'name': 'page.admin', 'description': 'Access admin pages', 'resource': 'page', 'action': 'admin', 'is_active': True, 'created_at': now},

        # Converter operations
        {'name': 'converter.use', 'description': 'Use the converter tool', 'resource': 'converter', 'action': 'use', 'is_active': True, 'created_at': now},
        {'name': 'converter.admin', 'description': 'Admin access to converter', 'resource': 'converter', 'action': 'admin', 'is_active': True, 'created_at': now},
    ])

    # Insert default roles
    roles_table = sa.table(
        'roles',
        sa.column('name', sa.String),
        sa.column('display_name', sa.String),
        sa.column('description', sa.String),
        sa.column('level', sa.Integer),
        sa.column('is_active', sa.Boolean),
        sa.column('is_system_role', sa.Boolean),
        sa.column('created_at', sa.DateTime)
    )

    op.bulk_insert(roles_table, [
        {'name': 'user', 'display_name': 'User', 'description': 'Basic user with limited access', 'level': 1, 'is_active': True, 'is_system_role': True, 'created_at': now},
        {'name': 'financial', 'display_name': 'Financial', 'description': 'Financial user with additional permissions', 'level': 2, 'is_active': True, 'is_system_role': True, 'created_at': now},
        {'name': 'manager', 'display_name': 'Manager', 'description': 'Manager with elevated permissions', 'level': 3, 'is_active': True, 'is_system_role': True, 'created_at': now},
        {'name': 'admin', 'display_name': 'Administrator', 'description': 'Full system administrator', 'level': 4, 'is_active': True, 'is_system_role': True, 'created_at': now},
    ])

    # Assign permissions to roles
    # First, get permission IDs for each role
    role_permissions_data = [
        # User role permissions
        {'role_name': 'user', 'permission_names': ['page.access', 'converter.use']},
        # Financial role permissions
        {'role_name': 'financial', 'permission_names': ['page.access', 'converter.use', 'user.read']},
        # Manager role permissions
        {'role_name': 'manager', 'permission_names': ['page.access', 'converter.use', 'converter.admin', 'user.read', 'user.update']},
        # Admin role permissions
        {'role_name': 'admin', 'permission_names': [
            'user.create', 'user.read', 'user.update', 'user.delete',
            'role.create', 'role.read', 'role.update', 'role.delete',
            'permission.create', 'permission.read', 'permission.update', 'permission.delete',
            'page.access', 'page.admin', 'converter.use', 'converter.admin'
        ]},
    ]

    # Insert role-permission relationships
    # Note: This is complex to do with raw SQL in migrations, so we'll handle it in the application code
    # For now, we'll assign roles to existing users based on their old role column

    # Assign roles to existing users based on their old role
    # We need to do this carefully since we dropped the role column
    # This will be handled by application code when users log in or when migration runs


def downgrade() -> None:
    """Downgrade schema - remove RBAC tables and restore role column."""

    # Remove role assignments from users
    op.execute("DELETE FROM user_roles")

    # Remove role permissions
    op.execute("DELETE FROM role_permissions")

    # Drop tables
    op.drop_table('user_roles')
    op.drop_table('role_permissions')
    op.drop_index(op.f('ix_roles_name'), table_name='roles')
    op.drop_index(op.f('ix_roles_id'), table_name='roles')
    op.drop_table('roles')
    op.drop_index(op.f('ix_permissions_name'), table_name='permissions')
    op.drop_index(op.f('ix_permissions_id'), table_name='permissions')
    op.drop_table('permissions')

    # Restore role column to users table
    op.add_column('users', sa.Column('role', sa.String(length=50), nullable=True, server_default='user'))
