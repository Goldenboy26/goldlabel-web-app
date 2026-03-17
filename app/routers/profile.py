from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app import crud, models
from app.core.exceptions import ValidationError, NotFoundError
from app.core.security import get_current_user
from app.schemas.user import UserResponse, UserUpdate, UserAccountStatusUpdate
from app.database import get_db

profile_router = APIRouter()
templates = Jinja2Templates(directory="src")


@profile_router.get("/profile")
async def profile_page(request: Request, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Render user's profile page"""
    # Prepare safe user dict
    user_safe = UserResponse.from_orm(current_user).dict()

    # Accessible pages
    if current_user.has_role("admin"):
        accessible_pages = crud.get_pages(db, is_active=True)
    else:
        accessible_pages = crud.get_user_pages(db, current_user.id)

    return templates.TemplateResponse(
        "authenticated_pages/profile.html",
        {
            "request": request,
            "user": user_safe,
            "accessible_pages": accessible_pages,
        },
    )


@profile_router.post("/api/profile/update")
async def update_profile(
    request: Request,
    username: str = Form(None),
    email: str = Form(None),
    current_password: str = Form(None),
    new_password: str = Form(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update profile information or change password."""
    try:
        # Update username/email
        if username or email:
            # Check uniqueness
            if username and crud.get_user_by_username(db, username=username) and username != current_user.username:
                return JSONResponse(status_code=400, content={"success": False, "message": "Username already taken"})
            if email and crud.get_user_by_email(db, email=email) and email != current_user.email:
                return JSONResponse(status_code=400, content={"success": False, "message": "Email already taken"})

            from app.schemas.user import UserUpdate as UserUpdateSchema
            update_data = {}
            if username:
                update_data["username"] = username
            if email:
                update_data["email"] = email
            user_update = UserUpdateSchema(**update_data)
            updated = crud.update_user(db, current_user.id, user_update)
            if not updated:
                raise ValidationError("Failed to update profile")

        # Change password
        if new_password:
            if not current_password:
                return JSONResponse(status_code=400, content={"success": False, "message": "Current password required to change password"})
            # Verify current password
            from app.crud import pwd_context
            if not pwd_context.verify(current_password, current_user.hashed_password):
                return JSONResponse(status_code=400, content={"success": False, "message": "Current password is incorrect"})
            # Update to new password
            # Simpler: manually set hashed password
            current_user.hashed_password = pwd_context.hash(new_password)
            db.commit()

        return JSONResponse(status_code=200, content={"success": True, "message": "Profile updated successfully"})
    except Exception as e:
        raise ValidationError(str(e))


@profile_router.get('/api/debug/whoami')
async def whoami(request: Request, db: Session = Depends(get_db)):
    """Debug endpoint - return current user info and presence of token cookie/authorization header."""
    from app.core.security import get_user_from_request
    token = None
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
    else:
        token = request.cookies.get('access_token')
    user = await get_user_from_request(request, db)
    return JSONResponse(status_code=200, content={
        'token_present': bool(token),
        'token_sample': token[:10] + '...' if token else None,
        'user': user.username if user else None,
        'roles': [r.name for r in user.roles] if user else []
    })
