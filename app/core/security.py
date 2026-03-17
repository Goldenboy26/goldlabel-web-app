"""
Security utilities for authentication and authorization.
"""
from datetime import datetime, timedelta
from typing import Optional

import jwt
from fastapi import Depends, Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app import models, crud
from app.core.config import settings
from app.core.constants import UserRole
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.database import get_db
from sqlalchemy.orm import joinedload

security = HTTPBearer(auto_error=False)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token with issued time and expiration."""
    to_encode = data.copy()
    now = datetime.utcnow()
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(hours=settings.ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire, "iat": now})
    # Ensure 'sub' is present for subject identification
    if "sub" not in to_encode:
        raise ValueError("Token payload must include 'sub' (username or subject)")
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[dict]:
    """Verify and decode a JWT token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


async def get_user_from_request(request: Request, db: Session) -> Optional[models.User]:
    token = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
    else:
        token = request.cookies.get("access_token")
        if token and " " in token:
            token = token.split(" ")[1]

    if not token:
        return None

    # 2. Verify Token
    payload = verify_token(token)
    if not payload:
        return None

    # 3. Get User (eager-load roles to make permission checks safe after the DB session closes)
    username = payload.get("sub")
    user = db.query(models.User).options(joinedload(models.User.roles)).filter(models.User.username == username).first()
    if not user or not user.is_active:
        return None

    return user

#
#
# def get_current_user(
#     request: Request,
#     credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
#     db: Session = Depends(get_db)
# ) -> models.User:
#     """Get current authenticated user from JWT token."""
#     # Try to get token from Authorization header
#     token = None
#     if credentials:
#         token = credentials.credentials
#     else:
#         # Try to get token from cookies
#         token = request.cookies.get("access_token")
#
#     if not token:
#         raise AuthenticationError("Not authenticated")
#
#     payload = verify_token(token)
#     if payload is None:
#         raise AuthenticationError("Invalid or expired token")
#
#     username: str = payload.get("sub")
#     if username is None:
#         raise AuthenticationError("Invalid token payload")
#
#     user = crud.get_user_by_username(db, username=username)
#     if user is None:
#         user = crud.get_user_by_email(db, email=username)
#
#     if user is None or not user.is_active:
#         raise AuthenticationError("User not found or inactive")
#
#     return user


async def get_current_user(
        request: Request,
        db: Session = Depends(get_db)
) -> models.User:
    user = await get_user_from_request(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


async def get_current_user_optional(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[models.User]:
    """Get current user if authenticated, otherwise return None."""
    try:
        return await get_current_user(request, db)
    except Exception:
        # Any error means no authenticated user available
        return None

def require_role(allowed_roles: list[str]):
    """Decorator factory for role-based access control."""
    def role_checker(current_user: models.User = Depends(get_current_user)) -> models.User:
        # Check if user has any of the required roles
        user_role_names = [role.name for role in current_user.roles]
        if not any(role_name in allowed_roles for role_name in user_role_names):
            raise AuthorizationError(
                f"Access denied. Required roles: {', '.join(allowed_roles)}"
            )
        return current_user
    return role_checker


def require_min_role(min_role: str):
    """Check if user has minimum role level."""
    def role_checker(current_user: models.User = Depends(get_current_user)) -> models.User:
        min_level = UserRole.get_level(min_role)
        if current_user.role_level < min_level:
            raise AuthorizationError(
                f"Access denied. Minimum role required: {min_role}"
            )
        return current_user
    return role_checker


def require_permission(permission_name: str):
    """Decorator factory for permission-based access control."""
    def permission_checker(
        current_user: models.User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> models.User:
        from app.role import user_has_permission
        if not user_has_permission(db, current_user.id, permission_name):
            raise AuthorizationError(
                f"Access denied. Required permission: {permission_name}"
            )
        return current_user
    return permission_checker


def require_any_permission(permission_names: list[str]):
    """Check if user has any of the specified permissions."""
    def permission_checker(
        current_user: models.User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> models.User:
        from app.role import user_has_any_permission
        if not user_has_any_permission(db, current_user.id, permission_names):
            raise AuthorizationError(
                f"Access denied. Required permissions: {', '.join(permission_names)}"
            )
        return current_user
    return permission_checker


# Convenience dependencies
require_manager = require_min_role(UserRole.MANAGER.value)
require_financial = require_min_role(UserRole.FINANCIAL.value)
require_admin = require_role([UserRole.ADMIN.value])

# Permission-based dependencies
require_user_management = require_permission("user.update")
require_role_management = require_permission("role.read")
require_permission_management = require_permission("permission.read")
require_converter_access = require_permission("converter.use")
require_converter_admin = require_permission("converter.admin")

# Page-based access control
def require_page_access(page_path: str):
    """Check if user has access to a specific page."""
    def page_checker(
        current_user: models.User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> models.User:

        if current_user.has_role(UserRole.ADMIN.value):
            return current_user

        from app.role import user_has_permission
        if user_has_permission(db, current_user.id, "page.admin"):
            return current_user

        if not crud.user_has_page_access(db, current_user.id, page_path):
            raise AuthorizationError(
                f"Access denied. You don't have permission to access {page_path}"
            )
        return current_user
    return page_checker


def get_user_accessible_pages(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> list[models.Page]:
    """Get all pages the current user has access to."""
    if current_user.has_role(UserRole.ADMIN.value):
        return crud.get_pages(db, is_active=True)

    from app.role import user_has_permission
    if user_has_permission(db, current_user.id, "page.admin"):
        return crud.get_pages(db, is_active=True)

    return crud.get_user_pages(db, current_user.id)
