"""
Authentication and authorization utilities.
DEPRECATED: Use app.core.security instead.
This file is kept for backward compatibility during migration.
"""
# Re-export from core.security for backward compatibility
from app.core.security import (
    create_access_token,
    verify_token,
    get_current_user,
    get_current_user_optional,
    require_role,
    require_min_role,
    require_manager,
    require_financial,
    require_admin,
)

__all__ = [
    "create_access_token",
    "verify_token",
    "get_current_user",
    "get_current_user_optional",
    "require_role",
    "require_min_role",
    "require_manager",
    "require_financial",
    "require_admin",
]

