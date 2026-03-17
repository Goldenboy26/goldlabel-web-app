from passlib.context import CryptContext
from sqlalchemy import or_
from sqlalchemy.orm import Session

import logging
import app.role as role_crud
from app import models, schemas

logger = logging.getLogger(__name__) 

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# User CRUD
def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).order_by(models.User.id).offset(skip).limit(limit).all()

def get_users_count(db: Session):
    return db.query(models.User).count()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = pwd_context.hash(user.password)
    db_user = models.User(
        email=user.email,
        username=user.username,
        hashed_password=hashed_password,
        is_active=user.active
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # Assign roles if specified (after commit so id exists)
    if user.role_ids:
        from app.role import assign_roles_to_user
        assign_roles_to_user(db, db_user.id, user.role_ids)

    return db_user

def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = get_user(db, user_id)
    if not db_user:
        return None

    update_data = user_update.model_dump(exclude_unset=True, exclude={'role_ids'})

    for field, value in update_data.items():
        setattr(db_user, field, value)

    # Handle role assignments
    if user_update.role_ids is not None:
        role_crud.assign_roles_to_user(db, user_id, user_update.role_ids)

    db.commit()
    db.refresh(db_user)
    return db_user


def update_account_status_user(db: Session, user_id: int, user_account_status_update: schemas.UserAccountStatusUpdate):
    db_user = get_user(db, user_id)
    if not db_user:
        return None

    update_data = user_account_status_update.model_dump(exclude_unset=True, exclude={'role_ids'})

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return db_user

def delete_user(db: Session, user_id: int):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    db.delete(db_user)
    db.commit()
    return db_user

# Authentication
def authenticate_user(db: Session, username: str, password: str):
    user = db.query(models.User).filter(
        or_(
            models.User.username == username,
            models.User.email == username
        )
    ).first()
    
    if not user:
        logger.warning("authenticate_user: user not found for %s", username)
        return None
    if not user.is_active:
        logger.warning("authenticate_user: inactive user %s", username)
        return None

    # Verify password (do not log plaintext password)
    try:
        valid = pwd_context.verify(password, user.hashed_password)
    except Exception as e:
        logger.exception("authenticate_user: verify error for user %s: %s", username, e)
        return None

    if not valid:
        logger.warning("authenticate_user: password verify failed for user %s", username)
        return None
    return user

# Product CRUD
def get_product(db: Session, product_id: int):
    return db.query(models.Product).filter(models.Product.id == product_id).first()

def get_products(db: Session, skip: int = 0, limit: int = 100, category: str = None):
    query = db.query(models.Product)
    if category:
        query = query.filter(models.Product.category == category)
    return query.offset(skip).order_by().all()

def create_product(db: Session, product: schemas.ProductCreate):
    db_product = models.Product(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

def update_product(db: Session, product_id: int, product_update: schemas.ProductUpdate):
    db_product = get_product(db, product_id)
    if not db_product:
        return None
    
    update_data = product_update.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(db_product, field, value)
    
    db.commit()
    db.refresh(db_product)
    return db_product

def delete_product(db: Session, product_id: int):
    db_product = get_product(db, product_id)
    if not db_product:
        return None
    db.delete(db_product)
    db.commit()
    return db_product

# Page CRUD
def get_page(db: Session, page_id: int):
    return db.query(models.Page).filter(models.Page.id == page_id).first()

def get_page_by_path(db: Session, path: str):
    return db.query(models.Page).filter(models.Page.path == path).first()

def get_pages(db: Session, skip: int = 0, limit: int = 100, is_active: bool = None):
    query = db.query(models.Page)
    if is_active is not None:
        query = query.filter(models.Page.is_active == is_active)
    return query.order_by(models.Page.name).offset(skip).limit(limit).all()

def create_page(db: Session, path: str, name: str, description: str = None, icon: str = None):
    db_page = models.Page(
        path=path,
        name=name,
        description=description,
        icon=icon,
        is_active=True
    )
    db.add(db_page)
    db.commit()
    db.refresh(db_page)
    return db_page

def update_page(db: Session, page_id: int, name: str = None, description: str = None, 
                icon: str = None, is_active: bool = None):
    db_page = get_page(db, page_id)
    if not db_page:
        return None
    
    if name is not None:
        db_page.name = name
    if description is not None:
        db_page.description = description
    if icon is not None:
        db_page.icon = icon
    if is_active is not None:
        db_page.is_active = is_active
    
    db.commit()
    db.refresh(db_page)
    return db_page

def delete_page(db: Session, page_id: int):
    db_page = get_page(db, page_id)
    if not db_page:
        return None
    db.delete(db_page)
    db.commit()
    return db_page

# User Page Permissions
def get_all_user_pages(db: Session):
    return [page for page in user.pages if page.is_active]

def get_user_pages(db: Session, user_id: int):
    """Get all pages a user has access to."""
    user = get_user(db, user_id)
    if not user:
        return []
    return [page for page in user.pages if page.is_active]

def get_user_page_ids(db: Session, user_id: int):
    """Get list of page IDs a user has access to."""
    user = get_user(db, user_id)
    if not user:
        return []
    return [page.id for page in user.pages if page.is_active]

def user_has_page_access(db: Session, user_id: int, page_path: str):
    """Check if user has access to a specific page."""
    user = get_user(db, user_id)
    if not user:
        return False
    page = get_page_by_path(db, page_path)
    if not page or not page.is_active:
        return False
    return page in user.pages

def grant_page_access(db: Session, user_id: int, page_id: int):
    """Grant a user access to a page."""
    user = get_user(db, user_id)
    page = get_page(db, page_id)
    if not user or not page:
        return False
    
    if page not in user.pages:
        user.pages.append(page)
        db.commit()
    return True

def revoke_page_access(db: Session, user_id: int, page_id: int):
    """Revoke a user's access to a page."""
    user = get_user(db, user_id)
    page = get_page(db, page_id)
    if not user or not page:
        return False
    
    if page in user.pages:
        user.pages.remove(page)
        db.commit()
    return True

def set_user_pages(db: Session, user_id: int, page_ids: list[int]):
    """Set all pages a user has access to (replaces existing permissions)."""
    user = get_user(db, user_id)
    if not user:
        return False
    
    # Get all pages
    pages = db.query(models.Page).filter(models.Page.id.in_(page_ids)).all()
    user.pages = pages
    db.commit()
    return True


