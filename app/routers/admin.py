"""
Admin router for managing pages, roles, permissions, and user permissions.
"""
from typing import Optional

from fastapi import APIRouter, Request, Depends, Form
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

import app.role as role_crud
from app import models, crud
from app.core.exceptions import NotFoundError, ValidationError
from app.core.security import require_admin, require_role_management, require_permission_management
from app.database import get_db
from app.schemas import role as role_schemas

admin_router = APIRouter()
templates = Jinja2Templates(directory="src")

@admin_router.get("/admin", response_class=HTMLResponse)
async def admin_page(
        request: Request,
        db: Session = Depends(get_db)
):
    from app.core.security import get_user_from_request

    current_user = await get_user_from_request(request, db)

    if current_user:
        from sqlalchemy.orm import joinedload
        current_user = db.query(models.User).options(joinedload(models.User.roles)).filter(models.User.id == current_user.id).first()

    # 1. Auth & Role Check (UI Friendly)
    if not current_user:
        return RedirectResponse(url="/login?error=session_expired", status_code=302)

    # Check if user has admin or manager role (both can access admin page)
    if not current_user.has_any_role(["admin", "manager"]):
        return RedirectResponse(url="/dashboard?error=insufficient_permissions", status_code=302)

    # 2. Database Fetching
    users_objs = crud.get_users(db, limit=1000)
    pages_objs = crud.get_pages(db, is_active=True, limit=1000)

    # 3. Serialization para sa Jinja2/JS
    user_permissions = {}
    for user in users_objs:
        user_permissions[str(user.id)] = [p.id for p in user.pages]

    from app.schemas.user import UserResponse

    user_safe = UserResponse.from_orm(current_user).dict()

    return templates.TemplateResponse(
        "authenticated_pages/admin.html",
        {
            "request": request,
            "user": user_safe,
            "users": jsonable_encoder(users_objs),
            "pages": jsonable_encoder(pages_objs),
            "user_permissions": user_permissions,
            "accessible_pages": jsonable_encoder(pages_objs)
        }
    )

@admin_router.get("/api/admin/users", response_class=JSONResponse)
async def get_all_users(
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get all users with their page permissions."""
    users = crud.get_users(db, limit=1000)
    pages = crud.get_pages(db, is_active=True, limit=1000)
    
    result = []
    for user in users:
        user_pages = crud.get_user_pages(db, user.id)
        result.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "roles": [
                {
                    "id": r.id,
                    "name": r.name,
                    "display_name": r.display_name,
                    "level": r.level
                }
                for r in user.roles
            ],
            "role": user.role,  # Backward compatibility
            "role_level": user.role_level,
            "is_active": user.is_active,
            "pages": [{"id": p.id, "path": p.path, "name": p.name} for p in user_pages]
        })
    
    return {"users": result, "pages": [{"id": p.id, "path": p.path, "name": p.name} for p in pages]}


@admin_router.get("/api/admin/pages", response_class=JSONResponse)
async def get_all_pages(
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get all pages."""
    pages = crud.get_pages(db, is_active=True, limit=1000)
    return {
        "pages": [
            {
                "id": p.id,
                "path": p.path,
                "name": p.name,
                "description": p.description,
                "icon": p.icon,
                "is_active": p.is_active
            }
            for p in pages
        ]
    }


@admin_router.post("/api/admin/pages", response_class=JSONResponse)
async def create_page(
    path: str = Form(...),
    name: str = Form(...),
    description: str = Form(None),
    icon: str = Form(None),
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a new page."""
    # Check if page already exists
    existing = crud.get_page_by_path(db, path)
    if existing:
        raise ValidationError(f"Page with path '{path}' already exists")
    
    page = crud.create_page(db, path=path, name=name, description=description, icon=icon)
    return {
        "id": page.id,
        "path": page.path,
        "name": page.name,
        "description": page.description,
        "icon": page.icon,
        "is_active": page.is_active
    }


@admin_router.put("/api/admin/pages/{page_id}", response_class=JSONResponse)
async def update_page(
    page_id: int,
    name: str = Form(None),
    description: str = Form(None),
    icon: str = Form(None),
    is_active: bool = Form(None),
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update a page."""
    page = crud.update_page(
        db, page_id,
        name=name,
        description=description,
        icon=icon,
        is_active=is_active
    )
    if not page:
        raise NotFoundError("Page not found")
    
    return {
        "id": page.id,
        "path": page.path,
        "name": page.name,
        "description": page.description,
        "icon": page.icon,
        "is_active": page.is_active
    }


@admin_router.delete("/api/admin/pages/{page_id}", response_class=JSONResponse)
async def delete_page(
    page_id: int,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Delete a page (soft delete by setting is_active=False)."""
    page = crud.update_page(db, page_id, is_active=False)
    if not page:
        raise NotFoundError("Page not found")
    
    return {"message": "Page deleted successfully"}


@admin_router.post("/api/admin/users/{user_id}/pages", response_class=JSONResponse)
async def set_user_pages(
    user_id: int,
    request: Request,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Set pages a user has access to."""
    form = await request.form()
    page_ids = [int(pid) for pid in form.getlist("page_ids")]
    
    user = crud.get_user(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    
    success = crud.set_user_pages(db, user_id, page_ids)
    if not success:
        raise ValidationError("Failed to set user pages")
    
    user_pages = crud.get_user_pages(db, user_id)
    return {
        "user_id": user_id,
        "pages": [{"id": p.id, "path": p.path, "name": p.name} for p in user_pages]
    }


@admin_router.get("/api/admin/users/{user_id}/pages", response_class=JSONResponse)
async def get_user_pages(
    user_id: int,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get pages a user has access to."""
    user = crud.get_user(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    
    user_pages = crud.get_user_pages(db, user_id)
    all_pages = crud.get_pages(db, is_active=True, limit=1000)
    
    return {
        "user_id": user_id,
        "user_pages": [{"id": p.id, "path": p.path, "name": p.name} for p in user_pages],
        "all_pages": [{"id": p.id, "path": p.path, "name": p.name} for p in all_pages]
    }


@admin_router.post("/api/admin/fix-manager-permissions", response_class=JSONResponse)
async def fix_manager_permissions(
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Fix permissions for all manager users - ensure they have converter access."""
    from app.utils.page_permissions import ensure_manager_has_converter, assign_role_defaults
    
    # Assign default pages to all users based on roles
    assign_role_defaults(db)
    
    # Get all manager users
    users = crud.get_users(db, limit=1000)
    managers = [u for u in users if u.role == 'manager']
    
    fixed_count = 0
    for manager in managers:
        if ensure_manager_has_converter(db, manager.id):
            fixed_count += 1
    
    return {
        "message": f"Fixed permissions for {fixed_count} manager(s)",
        "managers_checked": len(managers),
        "managers_fixed": fixed_count
    }


# ===== ROLE MANAGEMENT ENDPOINTS =====

@admin_router.get("/api/admin/roles", response_class=JSONResponse)
async def get_all_roles(
    include_permissions: bool = True,
    current_user: models.User = Depends(require_role_management),
    db: Session = Depends(get_db)
):
    """Get all roles with optional permissions."""
    roles = role_crud.get_roles(db, include_system_roles=True)

    result = []
    for role in roles:
        role_data = {
            "id": role.id,
            "name": role.name,
            "display_name": role.display_name,
            "description": role.description,
            "level": role.level,
            "is_active": role.is_active,
            "is_system_role": role.is_system_role,
            "user_count": len(role.users)
        }

        if include_permissions:
            role_data["permissions"] = [
                {
                    "id": p.id,
                    "name": p.name,
                    "resource": p.resource,
                    "action": p.action,
                    "description": p.description
                }
                for p in role.permissions
            ]

        result.append(role_data)

    return {"roles": result}


@admin_router.post("/api/admin/roles", response_class=JSONResponse)
async def create_role(
    role: role_schemas.RoleCreate,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a new role."""
    # Check if role already exists
    existing = role_crud.get_role_by_name(db, role.name)
    if existing:
        raise ValidationError(f"Role with name '{role.name}' already exists")

    new_role = role_crud.create_role(db, role)
    return {
        "id": new_role.id,
        "name": new_role.name,
        "display_name": new_role.display_name,
        "description": new_role.description,
        "level": new_role.level,
        "is_active": new_role.is_active,
        "is_system_role": new_role.is_system_role,
        "permissions": [
            {
                "id": p.id,
                "name": p.name,
                "resource": p.resource,
                "action": p.action
            }
            for p in new_role.permissions
        ]
    }


@admin_router.put("/api/admin/roles/{role_id}", response_class=JSONResponse)
async def update_role(
    role_id: int,
    role_update: role_schemas.RoleUpdate,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update an existing role."""
    # Prevent modification of system roles unless explicitly allowed
    existing_role = role_crud.get_role(db, role_id)
    if not existing_role:
        raise NotFoundError("Role not found")

    if existing_role.is_system_role and not current_user.has_role("admin"):
        raise ValidationError("Cannot modify system roles")

    updated_role = role_crud.update_role(db, role_id, role_update)
    if not updated_role:
        raise NotFoundError("Role not found")

    return {
        "id": updated_role.id,
        "name": updated_role.name,
        "display_name": updated_role.display_name,
        "description": updated_role.description,
        "level": updated_role.level,
        "is_active": updated_role.is_active,
        "is_system_role": updated_role.is_system_role,
        "permissions": [
            {
                "id": p.id,
                "name": p.name,
                "resource": p.resource,
                "action": p.action
            }
            for p in updated_role.permissions
        ]
    }


@admin_router.delete("/api/admin/roles/{role_id}", response_class=JSONResponse)
async def delete_role(
    role_id: int,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Delete a role (only non-system roles can be deleted)."""
    role = role_crud.get_role(db, role_id)
    if not role:
        raise NotFoundError("Role not found")

    if role.is_system_role:
        raise ValidationError("Cannot delete system roles")

    success = role_crud.delete_role(db, role_id)
    if not success:
        raise ValidationError("Failed to delete role")

    return {"message": "Role deleted successfully"}


# ===== PERMISSION MANAGEMENT ENDPOINTS =====

@admin_router.get("/api/admin/permissions", response_class=JSONResponse)
async def get_all_permissions(
    resource: Optional[str] = None,
    current_user: models.User = Depends(require_permission_management),
    db: Session = Depends(get_db)
):
    """Get all permissions with optional filtering."""
    permissions = role_crud.get_permissions(db, resource=resource, is_active=True)

    return {
        "permissions": [
            {
                "id": p.id,
                "name": p.name,
                "resource": p.resource,
                "action": p.action,
                "description": p.description,
                "is_active": p.is_active,
                "role_count": len(p.roles)
            }
            for p in permissions
        ]
    }


@admin_router.post("/api/admin/permissions", response_class=JSONResponse)
async def create_permission(
    permission: role_schemas.PermissionCreate,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a new permission."""
    # Check if permission already exists
    existing = role_crud.get_permission_by_name(db, permission.name)
    if existing:
        raise ValidationError(f"Permission with name '{permission.name}' already exists")

    new_permission = role_crud.create_permission(db, permission)
    return {
        "id": new_permission.id,
        "name": new_permission.name,
        "resource": new_permission.resource,
        "action": new_permission.action,
        "description": new_permission.description,
        "is_active": new_permission.is_active
    }


@admin_router.put("/api/admin/permissions/{permission_id}", response_class=JSONResponse)
async def update_permission(
    permission_id: int,
    permission_update: role_schemas.PermissionUpdate,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update an existing permission."""
    updated_permission = role_crud.update_permission(db, permission_id, permission_update)
    if not updated_permission:
        raise NotFoundError("Permission not found")

    return {
        "id": updated_permission.id,
        "name": updated_permission.name,
        "resource": updated_permission.resource,
        "action": updated_permission.action,
        "description": updated_permission.description,
        "is_active": updated_permission.is_active
    }


# ===== USER ROLE MANAGEMENT ENDPOINTS =====

@admin_router.get("/api/admin/users/{user_id}/roles", response_class=JSONResponse)
async def get_user_roles(
    user_id: int,
    current_user: models.User = Depends(require_role_management),
    db: Session = Depends(get_db)
):
    """Get roles assigned to a user."""
    user = crud.get_user(db, user_id)
    if not user:
        raise NotFoundError("User not found")

    all_roles = role_crud.get_roles(db, include_system_roles=True)

    return {
        "user_id": user_id,
        "user_roles": [
            {
                "id": r.id,
                "name": r.name,
                "display_name": r.display_name,
                "level": r.level
            }
            for r in user.roles
        ],
        "all_roles": [
            {
                "id": r.id,
                "name": r.name,
                "display_name": r.display_name,
                "level": r.level,
                "is_system_role": r.is_system_role
            }
            for r in all_roles
        ]
    }


@admin_router.post("/api/admin/users/{user_id}/roles", response_class=JSONResponse)
async def assign_user_roles(
    user_id: int,
    role_assignment: role_schemas.UserRoleAssignment,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Assign roles to a user."""
    user = crud.get_user(db, user_id)
    if not user:
        raise NotFoundError("User not found")

    success = role_crud.assign_roles_to_user(db, user_id, role_assignment.role_ids)
    if not success:
        raise ValidationError("Failed to assign roles")

    # Refresh user roles
    user = crud.get_user(db, user_id)
    return {
        "user_id": user_id,
        "roles": [
            {
                "id": r.id,
                "name": r.name,
                "display_name": r.display_name,
                "level": r.level
            }
            for r in user.roles
        ]
    }


@admin_router.post("/api/admin/roles/{role_id}/permissions", response_class=JSONResponse)
async def assign_role_permissions(
    role_id: int,
    permission_assignment: role_schemas.RolePermissionAssignment,
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Assign permissions to a role."""
    role = role_crud.get_role(db, role_id)
    if not role:
        raise NotFoundError("Role not found")

    success = role_crud.set_role_permissions(db, role_id, permission_assignment.permission_ids)
    if not success:
        raise ValidationError("Failed to assign permissions")

    # Refresh role permissions
    role = role_crud.get_role(db, role_id)
    return {
        "role_id": role_id,
        "permissions": [
            {
                "id": p.id,
                "name": p.name,
                "resource": p.resource,
                "action": p.action
            }
            for p in role.permissions
        ]
    }


# ===== UTILITY ENDPOINTS =====

@admin_router.post("/api/admin/initialize-rbac", response_class=JSONResponse)
async def initialize_rbac_system(
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Initialize the RBAC system with default roles and permissions."""
    try:
        permissions_created = role_crud.create_default_permissions(db)
        roles_created = role_crud.create_default_roles(db)

        return {
            "message": "RBAC system initialized successfully",
            "permissions_created": len(permissions_created),
            "roles_created": len(roles_created)
        }
    except Exception as e:
        raise ValidationError(f"Failed to initialize RBAC system: {str(e)}")


@admin_router.post("/api/admin/migrate-users-to-rbac", response_class=JSONResponse)
async def migrate_users_to_rbac(
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Migrate existing users from old role system to new RBAC system."""
    try:
        users = crud.get_users(db, limit=10000)
        migrated_count = 0

        # Create a mapping from old roles to new role names
        role_mapping = {
            "user": "user",
            "financial": "financial",
            "manager": "manager",
            "admin": "admin"
        }

        for user in users:
            # Skip users who already have roles assigned
            if user.roles:
                continue

            # Get the old role (this might be stored somewhere or we need to infer it)
            # For now, we'll assign default roles based on some logic
            # In a real migration, you'd need to get this from a backup or old column

            # Default assignment - you may need to customize this based on your data
            old_role = getattr(user, 'old_role', None) or 'user'

            if old_role in role_mapping:
                role_name = role_mapping[old_role]
                role = role_crud.get_role_by_name(db, role_name)
                if role:
                    role_crud.add_roles_to_user(db, user.id, [role.id])
                    migrated_count += 1

        return {
            "message": f"Successfully migrated {migrated_count} users to RBAC system",
            "total_users": len(users),
            "migrated_users": migrated_count
        }
    except Exception as e:
        raise ValidationError(f"Failed to migrate users: {str(e)}")


@admin_router.get("/api/admin/rbac-status", response_class=JSONResponse)
async def get_rbac_status(
    current_user: models.User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get the current status of the RBAC system."""
    permission_count = len(role_crud.get_permissions(db))
    role_count = len(role_crud.get_roles(db))
    user_count = len(crud.get_users(db))

    return {
        "permissions_count": permission_count,
        "roles_count": role_count,
        "users_count": user_count,
        "system_initialized": permission_count > 0 and role_count > 0
    }

