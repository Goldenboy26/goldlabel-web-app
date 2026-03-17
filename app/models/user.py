from sqlalchemy import Column, Integer, Boolean
from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import relationship
from app.models.user_page_permission import user_page_permissions

from app.database import Base

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, nullable=True, onupdate=func.now())

    # Relationship to roles
    roles = relationship(
        "Role",
        secondary="user_roles",
        back_populates="users"
    )

    # Relationship to pages through permissions
    pages = relationship(
        "Page",
        secondary=user_page_permissions,
        back_populates="users"
    )

    @property
    def role(self) -> str:
        """Get the primary role name for backward compatibility."""
        if self.roles:
            # Return the role with the highest level
            return max(self.roles, key=lambda r: r.level).name
        return "user"

    @property
    def role_level(self) -> int:
        """Get the highest role level for this user."""
        if self.roles:
            return max(r.level for r in self.roles)
        return 1

    def has_role(self, role_name: str) -> bool:
        """Check if user has a specific role (case-insensitive)."""
        if not role_name:
            return False
        role_name_norm = role_name.strip().lower()
        return any((role.name or '').strip().lower() == role_name_norm for role in self.roles)

    def has_permission(self, permission_name: str) -> bool:
        """Check if user has a specific permission through any of their roles."""
        for role in self.roles:
            if any(perm.name == permission_name for perm in role.permissions):
                return True
        return False

    def has_any_role(self, role_names: list[str]) -> bool:
        """Check if user has any of the specified roles."""
        return any(self.has_role(role_name) for role_name in role_names)

    def has_min_role_level(self, min_level: int) -> bool:
        """Check if user has minimum role level."""
        return self.role_level >= min_level
