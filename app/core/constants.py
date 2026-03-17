"""
Application-wide constants and enumerations.
"""
from enum import Enum


class UserRole(str, Enum):
    """User role enumeration with hierarchy levels."""
    USER = "user"
    FINANCIAL = "financial"
    MANAGER = "manager"
    ADMIN = "admin"
    
    @classmethod
    def get_level(cls, role: str) -> int:
        """Get hierarchy level for a role."""
        levels = {
            cls.USER: 1,
            cls.FINANCIAL: 2,
            cls.MANAGER: 3,
            cls.ADMIN: 4,
        }
        return levels.get(role, 0)
    
    @classmethod
    def has_permission(cls, user_role: str, required_role: str) -> bool:
        """Check if user role has permission for required role."""
        return cls.get_level(user_role) >= cls.get_level(required_role)


class ResponseType(str, Enum):
    """Response type enumeration."""
    JSON = "json"
    XML = "xml"


class ConversionStatus(str, Enum):
    """Conversion status enumeration."""
    SUCCESS = "Success"
    ERROR = "Error"
    PENDING = "Pending"


class HTTPStatusMessages:
    """Standard HTTP status messages."""

    def __init__(self):
        pass

    UNAUTHORIZED = "Authentication required"
    FORBIDDEN = "Insufficient permissions"
    NOT_FOUND = "Resource not found"
    VALIDATION_ERROR = "Validation error"
    INTERNAL_ERROR = "Internal server error"


# File upload constants
ALLOWED_FILE_EXTENSIONS = {".xlsx", ".xls", ".csv", ".xml", ".zip"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

