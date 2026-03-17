from fastapi import APIRouter, Form, Depends, Request
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import JSONResponse
from starlette.templating import Jinja2Templates

from app import crud, models
from app.core.exceptions import ConflictError, ValidationError, NotFoundError
from app.core.security import get_current_user
from app.crud import get_user_by_email, get_user_by_username, create_user, update_user, update_account_status_user
from app.database import get_db
from app.schemas import UserCreate
from app.schemas.user import UserAccountStatusUpdate

user_management_router = APIRouter()
templates = Jinja2Templates(directory="src")


@user_management_router.get("/user_management", name="user_management")
async def user_management_page(
        request: Request,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """User Management"""
    from app.core.security import require_page_access
    # Check page access
    # page_checker = require_page_access("/user_management")
    # page_checker(current_user, db)

    # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # current_user = jsonable_encoder(current_user)

    # users = crud.get_users(db)
    # pages_objs = crud.get_pages(db, is_active=True, limit=1000)

    # if not users:
    #     raise NotFoundError("Users not found")
    #
    # pages = crud.get_pages(db)

    # user_page_permission = {}
    # for user in users:
    #     user_page_permission[str(user.id)] = [p.name for p in user.pages]

    return templates.TemplateResponse(
        "authenticated_pages/user_management.html",
        {
            "request": request,
            # "user": current_user,
            # "users": users,
            # "accessible_pages": jsonable_encoder(pages_objs),
            # "user_accessible_pages": user_page_permission
        }
    )

@user_management_router.post("/api/user_management/register")
async def register(
        request: Request,
        email: str = Form(...),
        username: str = Form(...),
        password: str = Form(...),
        role: str = Form("user"),
        is_active: bool = Form(...),
        page: str = Form(...),
        db: Session = Depends(get_db)
):
    """Register endpoint - accepts form data"""
    # Validate role
    if role not in ["user", "manager", "financial", "admin"]:
        role = "user"

    # Check if user already exists
    if get_user_by_email(db, email=email):
        raise ConflictError("Email already registered")

    if get_user_by_username(db, username=username):
        raise ConflictError("Username already taken")

    # Create user
    try:
        user_data = UserCreate(
            email=email,
            username=username,
            password=password,
            role=role,
            active=is_active
        )

        user = create_user(db, user_data)

        from app.utils.page_permissions import assign_default_pages_to_user
        assign_default_pages_to_user(db, user.id, user.role)

        response = JSONResponse(status_code=status.HTTP_200_OK, content={"success_response": 'User successfully registered'})

        return response
    except Exception as e:
        raise ValidationError(str(e))

@user_management_router.post("/api/user_management/{user_id}")
async def register(
        request: Request,
        user_id: int,
        active: bool = Form(...),
        db: Session = Depends(get_db)
):
    """Register endpoint - accepts form data"""

    # Create user
    try:
        user_update_data = UserAccountStatusUpdate(
            is_active=active
        )

        user = update_account_status_user(db, user_id, user_update_data)

        from app.utils.page_permissions import assign_default_pages_to_user
        assign_default_pages_to_user(db, user.id, user.role)

        response = JSONResponse(status_code=status.HTTP_200_OK,
                                content={"success_response": 'User successfully registered'})

        return response
    except Exception as e:
        raise ValidationError(str(e))
