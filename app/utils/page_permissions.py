"""
Utility functions for managing default page permissions based on user roles.
"""
from sqlalchemy.orm import Session

from app import crud


def assign_default_pages_to_user(db: Session, user_id: int, role: str):
    """
    Assign default pages to a user based on their role.
    
    Default assignments:
    - All users: Dashboard
    - Managers/Admins: Dashboard, Converter
    - Admins: All pages
    """
    user = crud.get_user(db, user_id)
    if not user:
        return False
    
    # Get all pages
    all_pages = crud.get_pages(db, is_active=True, limit=1000)
    page_map = {p.path: p for p in all_pages}
    
    # Determine which pages to assign
    pages_to_assign = []
    
    # All users get Dashboard
    if '/dashboard' in page_map:
        pages_to_assign.append(page_map['/dashboard'].id)
    
    # Managers and Admins get Converter
    if role in ['manager', 'admin'] and '/converter' in page_map:
        pages_to_assign.append(page_map['/converter'].id)
    
    # Admins get all pages
    if role == 'admin':
        pages_to_assign = [p.id for p in all_pages]
    
    # Set the pages
    if pages_to_assign:
        crud.set_user_pages(db, user_id, pages_to_assign)
    
    return True


def ensure_manager_has_converter(db: Session, user_id: int):
    """Ensure a manager user has access to the converter page."""
    user = crud.get_user(db, user_id)
    if not user or user.role != 'manager':
        return False
    
    # Get converter page
    converter_page = crud.get_page_by_path(db, '/converter')
    if not converter_page:
        return False
    
    # Check if user already has access
    if crud.user_has_page_access(db, user_id, '/converter'):
        return True
    
    # Grant access
    return crud.grant_page_access(db, user_id, converter_page.id)


def assign_role_defaults(db: Session):
    """Assign default pages to all users based on their roles."""
    users = crud.get_users(db, limit=1000)
    
    for user in users:
        assign_default_pages_to_user(db, user.id, user.role)
    
    return True

