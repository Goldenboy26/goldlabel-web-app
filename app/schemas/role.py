from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class PermissionBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Permission name (e.g., 'create_user')")
    description: Optional[str] = Field(None, max_length=255, description="Permission description")
    resource: str = Field(..., min_length=1, max_length=100, description="Resource name (e.g., 'user', 'post')")
    action: str = Field(..., min_length=1, max_length=50, description="Action name (e.g., 'create', 'read', 'update', 'delete')")
    is_active: bool = Field(True, description="Whether the permission is active")


class PermissionCreate(PermissionBase):
    pass


class PermissionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    resource: Optional[str] = Field(None, min_length=1, max_length=100)
    action: Optional[str] = Field(None, min_length=1, max_length=50)
    is_active: Optional[bool] = None


class Permission(PermissionBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class RoleBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Role name (e.g., 'admin')")
    display_name: str = Field(..., min_length=1, max_length=100, description="Display name (e.g., 'Administrator')")
    description: Optional[str] = Field(None, max_length=255, description="Role description")
    level: int = Field(1, ge=1, description="Role hierarchy level (higher = more permissions)")
    is_active: bool = Field(True, description="Whether the role is active")


class RoleCreate(RoleBase):
    permission_ids: Optional[List[int]] = Field(default_factory=list, description="List of permission IDs to assign")


class RoleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    level: Optional[int] = Field(None, ge=1)
    is_active: Optional[bool] = None
    permission_ids: Optional[List[int]] = Field(None, description="List of permission IDs to assign (replaces existing)")


class Role(RoleBase):
    id: int
    is_system_role: bool
    created_at: datetime
    updated_at: Optional[datetime]
    permissions: List[Permission] = Field(default_factory=list)
    user_count: Optional[int] = Field(None, description="Number of users with this role")

    class Config:
        from_attributes = True


class UserRoleAssignment(BaseModel):
    user_id: int
    role_ids: List[int] = Field(..., description="List of role IDs to assign to user")


class RolePermissionAssignment(BaseModel):
    role_id: int
    permission_ids: List[int] = Field(..., description="List of permission IDs to assign to role")


# Response schemas for bulk operations
class BulkRoleResponse(BaseModel):
    success: bool
    message: str
    created_count: Optional[int] = None
    updated_count: Optional[int] = None
    errors: Optional[List[str]] = None


class BulkPermissionResponse(BaseModel):
    success: bool
    message: str
    created_count: Optional[int] = None
    updated_count: Optional[int] = None
    errors: Optional[List[str]] = None
