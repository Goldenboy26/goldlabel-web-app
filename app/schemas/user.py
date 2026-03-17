"""
User-related Pydantic schemas.
"""
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.role import Role


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)


class UserCreate(UserBase):
    """Schema for user creation."""
    password: str = Field(..., min_length=6)
    role_ids: Optional[List[int]] = Field(default_factory=list, description="List of role IDs to assign")
    active: bool = Field(default=True)

    @field_validator('username')
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username format."""
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username must be alphanumeric with underscores or hyphens')
        return v


class UserUpdate(BaseModel):
    """Schema for user updates."""
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    role_ids: Optional[List[int]] = Field(None, description="List of role IDs to assign (replaces existing)")
    is_active: Optional[bool] = None

class UserAccountStatusUpdate(BaseModel):
    """Schema for user account update."""
    is_active: Optional[bool] = None

class UserResponse(UserBase):
    """Schema for user response."""
    id: int
    roles: List[Role] = Field(default_factory=list)
    role: Optional[str] = Field(None, description="Primary role name (backward compatibility)")
    role_level: Optional[int] = Field(None, description="Highest role level")
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    """Schema for login request."""
    username: str  # Can be username or email
    password: str


class RegisterRequest(BaseModel):
    """Schema for registration request."""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    role_ids: Optional[List[int]] = Field(default_factory=list, description="List of role IDs to assign")


class UserRoleUpdate(BaseModel):
    """Schema for updating user roles."""
    role_ids: List[int] = Field(..., description="List of role IDs to assign to user")

