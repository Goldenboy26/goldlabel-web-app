from typing import List, Optional

from sqlalchemy.orm import Session

from app import models
from app.schemas import role as role_schemas


# Permission CRUD operations
def get_permission(db: Session, permission_id: int) -> Optional[models.Permission]:
    """Get a permission by ID."""
    return db.query(models.Permission).filter(models.Permission.id == permission_id).first()


def get_permission_by_name(db: Session, name: str) -> Optional[models.Permission]:
    """Get a permission by name."""
    return db.query(models.Permission).filter(models.Permission.name == name).first()


def get_permissions(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    resource: Optional[str] = None
) -> List[models.Permission]:
    """Get all permissions with optional filtering."""
    query = db.query(models.Permission)

    if is_active is not None:
        query = query.filter(models.Permission.is_active == is_active)

    if resource:
        query = query.filter(models.Permission.resource == resource)

    return query.order_by(models.Permission.resource, models.Permission.action).offset(skip).limit(limit).all()


def create_permission(db: Session, permission: role_schemas.PermissionCreate) -> models.Permission:
    """Create a new permission."""
    db_permission = models.Permission(**permission.model_dump())
    db.add(db_permission)
    db.commit()
    db.refresh(db_permission)
    return db_permission


def update_permission(
    db: Session,
    permission_id: int,
    permission_update: role_schemas.PermissionUpdate
) -> Optional[models.Permission]:
    """Update an existing permission."""
    db_permission = get_permission(db, permission_id)
    if not db_permission:
        return None

    update_data = permission_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_permission, field, value)

    db.commit()
    db.refresh(db_permission)
    return db_permission


def delete_permission(db: Session, permission_id: int) -> bool:
    """Delete a permission."""
    db_permission = get_permission(db, permission_id)
    if not db_permission:
        return False

    db.delete(db_permission)
    db.commit()
    return True


# Role CRUD operations
def get_role(db: Session, role_id: int) -> Optional[models.Role]:
    """Get a role by ID."""
    return db.query(models.Role).filter(models.Role.id == role_id).first()


def get_role_by_name(db: Session, name: str) -> Optional[models.Role]:
    """Get a role by name."""
    return db.query(models.Role).filter(models.Role.name == name).first()


def get_roles(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    include_system_roles: bool = True
) -> List[models.Role]:
    """Get all roles with optional filtering."""
    query = db.query(models.Role)

    if is_active is not None:
        query = query.filter(models.Role.is_active == is_active)

    if not include_system_roles:
        query = query.filter(models.Role.is_system_role == False)

    return query.order_by(models.Role.level.desc(), models.Role.name).offset(skip).limit(limit).all()


def create_role(db: Session, role: role_schemas.RoleCreate) -> models.Role:
    """Create a new role."""
    # Create role without permissions first
    role_data = role.model_dump(exclude={'permission_ids'})
    db_role = models.Role(**role_data)

    # Add permissions if specified
    if role.permission_ids:
        permissions = db.query(models.Permission).filter(
            models.Permission.id.in_(role.permission_ids)
        ).all()
        db_role.permissions = permissions

    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return db_role


def update_role(
    db: Session,
    role_id: int,
    role_update: role_schemas.RoleUpdate
) -> Optional[models.Role]:
    """Update an existing role."""
    db_role = get_role(db, role_id)
    if not db_role:
        return None

    # Don't allow updating system roles unless explicitly allowed
    if db_role.is_system_role and role_update.name is not None:
        # Could add additional validation here
        pass

    update_data = role_update.model_dump(exclude_unset=True, exclude={'permission_ids'})
    for field, value in update_data.items():
        setattr(db_role, field, value)

    # Update permissions if specified
    if role_update.permission_ids is not None:
        permissions = db.query(models.Permission).filter(
            models.Permission.id.in_(role_update.permission_ids)
        ).all()
        db_role.permissions = permissions

    db.commit()
    db.refresh(db_role)
    return db_role


def delete_role(db: Session, role_id: int) -> bool:
    """Delete a role (only non-system roles can be deleted)."""
    db_role = get_role(db, role_id)
    if not db_role or db_role.is_system_role:
        return False

    db.delete(db_role)
    db.commit()
    return True


# Role-Permission relationship management
def add_permissions_to_role(db: Session, role_id: int, permission_ids: List[int]) -> bool:
    """Add permissions to a role."""
    db_role = get_role(db, role_id)
    if not db_role:
        return False

    permissions = db.query(models.Permission).filter(
        models.Permission.id.in_(permission_ids)
    ).all()

    for permission in permissions:
        if permission not in db_role.permissions:
            db_role.permissions.append(permission)

    db.commit()
    return True


def remove_permissions_from_role(db: Session, role_id: int, permission_ids: List[int]) -> bool:
    """Remove permissions from a role."""
    db_role = get_role(db, role_id)
    if not db_role:
        return False

    permissions = db.query(models.Permission).filter(
        models.Permission.id.in_(permission_ids)
    ).all()

    for permission in permissions:
        if permission in db_role.permissions:
            db_role.permissions.remove(permission)

    db.commit()
    return True


def set_role_permissions(db: Session, role_id: int, permission_ids: List[int]) -> bool:
    """Set all permissions for a role (replaces existing)."""
    db_role = get_role(db, role_id)
    if not db_role:
        return False

    permissions = db.query(models.Permission).filter(
        models.Permission.id.in_(permission_ids)
    ).all()

    db_role.permissions = permissions
    db.commit()
    return True


# User-Role relationship management
def assign_roles_to_user(db: Session, user_id: int, role_ids: List[int]) -> bool:
    """Assign roles to a user."""
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        return False

    roles = db.query(models.Role).filter(models.Role.id.in_(role_ids)).all()
    db_user.roles = roles
    db.commit()
    return True


def add_roles_to_user(db: Session, user_id: int, role_ids: List[int]) -> bool:
    """Add roles to a user (without removing existing roles)."""
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        return False

    roles = db.query(models.Role).filter(models.Role.id.in_(role_ids)).all()

    for role in roles:
        if role not in db_user.roles:
            db_user.roles.append(role)

    db.commit()
    return True


def remove_roles_from_user(db: Session, user_id: int, role_ids: List[int]) -> bool:
    """Remove roles from a user."""
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        return False

    roles = db.query(models.Role).filter(models.Role.id.in_(role_ids)).all()

    for role in roles:
        if role in db_user.roles:
            db_user.roles.remove(role)

    db.commit()
    return True


# Utility functions
def get_user_permissions(db: Session, user_id: int) -> List[models.Permission]:
    """Get all permissions for a user through their roles."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return []

    permissions = set()
    for role in user.roles:
        for permission in role.permissions:
            permissions.add(permission)

    return list(permissions)


def user_has_permission(db: Session, user_id: int, permission_name: str) -> bool:
    """Check if a user has a specific permission."""
    permissions = get_user_permissions(db, user_id)
    return any(p.name == permission_name for p in permissions)


def user_has_any_permission(db: Session, user_id: int, permission_names: List[str]) -> bool:
    """Check if a user has any of the specified permissions."""
    permissions = get_user_permissions(db, user_id)
    user_permission_names = {p.name for p in permissions}
    return bool(user_permission_names.intersection(set(permission_names)))


def get_users_with_role(db: Session, role_id: int) -> List[models.User]:
    """Get all users with a specific role."""
    role = get_role(db, role_id)
    if not role:
        return []
    return role.users


def get_roles_with_permission(db: Session, permission_id: int) -> List[models.Role]:
    """Get all roles with a specific permission."""
    permission = get_permission(db, permission_id)
    if not permission:
        return []
    return permission.roles


# Bulk operations
def create_default_permissions(db: Session) -> List[models.Permission]:
    """Create default permissions for common operations."""
    default_permissions = [
        # User management
        {"name": "user.create", "resource": "user", "action": "create", "description": "Create new users"},
        {"name": "user.read", "resource": "user", "action": "read", "description": "View user information"},
        {"name": "user.update", "resource": "user", "action": "update", "description": "Update user information"},
        {"name": "user.delete", "resource": "user", "action": "delete", "description": "Delete users"},

        # Role management
        {"name": "role.create", "resource": "role", "action": "create", "description": "Create new roles"},
        {"name": "role.read", "resource": "role", "action": "read", "description": "View role information"},
        {"name": "role.update", "resource": "role", "action": "update", "description": "Update role information"},
        {"name": "role.delete", "resource": "role", "action": "delete", "description": "Delete roles"},

        # Permission management
        {"name": "permission.create", "resource": "permission", "action": "create", "description": "Create new permissions"},
        {"name": "permission.read", "resource": "permission", "action": "read", "description": "View permission information"},
        {"name": "permission.update", "resource": "permission", "action": "update", "description": "Update permission information"},
        {"name": "permission.delete", "resource": "permission", "action": "delete", "description": "Delete permissions"},

        # Page access
        {"name": "page.access", "resource": "page", "action": "access", "description": "Access application pages"},
        {"name": "page.admin", "resource": "page", "action": "admin", "description": "Access admin pages"},

        # Converter operations
        {"name": "converter.use", "resource": "converter", "action": "use", "description": "Use the converter tool"},
        {"name": "converter.admin", "resource": "converter", "action": "admin", "description": "Admin access to converter"},
    ]

    created_permissions = []
    for perm_data in default_permissions:
        # Check if permission already exists
        existing = get_permission_by_name(db, perm_data["name"])
        if not existing:
            permission = create_permission(db, role_schemas.PermissionCreate(**perm_data))
            created_permissions.append(permission)

    return created_permissions


def create_default_roles(db: Session) -> List[models.Role]:
    """Create default roles with appropriate permissions."""
    # Ensure default permissions exist
    create_default_permissions(db)

    default_roles = [
        {
            "name": "user",
            "display_name": "User",
            "description": "Basic user with limited access",
            "level": 1,
            "is_system_role": True,
            "permission_names": ["page.access", "converter.use"]
        },
        {
            "name": "financial",
            "display_name": "Financial",
            "description": "Financial user with additional permissions",
            "level": 2,
            "is_system_role": True,
            "permission_names": ["page.access", "converter.use", "user.read"]
        },
        {
            "name": "manager",
            "display_name": "Manager",
            "description": "Manager with elevated permissions",
            "level": 3,
            "is_system_role": True,
            "permission_names": ["page.access", "converter.use", "converter.admin", "user.read", "user.update"]
        },
        {
            "name": "admin",
            "display_name": "Administrator",
            "description": "Full system administrator",
            "level": 4,
            "is_system_role": True,
            "permission_names": [
                "user.create", "user.read", "user.update", "user.delete",
                "role.create", "role.read", "role.update", "role.delete",
                "permission.create", "permission.read", "permission.update", "permission.delete",
                "page.access", "page.admin", "converter.use", "converter.admin"
            ]
        }
    ]

    created_roles = []
    for role_data in default_roles:
        # Check if role already exists
        existing = get_role_by_name(db, role_data["name"])
        if not existing:
            # Get permission IDs
            permission_names = role_data.pop("permission_names")
            permissions = db.query(models.Permission).filter(
                models.Permission.name.in_(permission_names)
            ).all()
            permission_ids = [p.id for p in permissions]

            role_create = role_schemas.RoleCreate(**role_data, permission_ids=permission_ids)
            role = create_role(db, role_create)
            created_roles.append(role)

    return created_roles
