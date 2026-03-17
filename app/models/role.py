from sqlalchemy import Column, Integer, String, Boolean, DateTime, func, Table, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base

# Association table for many-to-many relationship between roles and permissions
role_permissions = Table(
    'role_permissions',
    Base.metadata,
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True),
    Column('permission_id', Integer, ForeignKey('permissions.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=func.now())
)

# Association table for many-to-many relationship between users and roles
user_roles = Table(
    'user_roles',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True),
    Column('assigned_at', DateTime, default=func.now())
)

class Permission(Base):
    """Permission model - represents a specific action or capability."""
    __tablename__ = 'permissions'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)  # e.g., 'create_user', 'delete_post'
    description = Column(String(255), nullable=True)
    resource = Column(String(100), nullable=False)  # e.g., 'user', 'post', 'page'
    action = Column(String(50), nullable=False)  # e.g., 'create', 'read', 'update', 'delete'
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, nullable=True, onupdate=func.now())

    # Relationship to roles through permissions
    roles = relationship(
        "Role",
        secondary=role_permissions,
        back_populates="permissions"
    )

    def __repr__(self):
        return f"<Permission(name='{self.name}', resource='{self.resource}', action='{self.action}')>"


class Role(Base):
    """Role model - represents a collection of permissions."""
    __tablename__ = 'roles'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)  # e.g., 'admin', 'editor'
    display_name = Column(String(100), nullable=False)  # e.g., 'Administrator', 'Content Editor'
    description = Column(String(255), nullable=True)
    level = Column(Integer, nullable=False, default=1)  # Hierarchy level (higher = more permissions)
    is_active = Column(Boolean, nullable=False, default=True)
    is_system_role = Column(Boolean, nullable=False, default=False)  # Cannot be deleted/modified
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, nullable=True, onupdate=func.now())

    # Relationship to permissions
    permissions = relationship(
        "Permission",
        secondary=role_permissions,
        back_populates="roles",
        lazy="dynamic"
    )

    # Relationship to users
    users = relationship(
        "User",
        secondary=user_roles,
        back_populates="roles",
        lazy="dynamic"
    )

    def __repr__(self):
        return f"<Role(name='{self.name}', level={self.level})>"
