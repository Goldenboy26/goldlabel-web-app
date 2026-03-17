from app import models
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette import status

from app.core.config import settings
from app.core.exceptions import ConflictError, ValidationError
from app.core.security import create_access_token, get_current_user_optional
from app.crud import authenticate_user, create_user, get_user_by_email, get_user_by_username
from app.database import get_db
from app.schemas import UserCreate

auth_router = APIRouter()
templates = Jinja2Templates(directory="src")

@auth_router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request,
                     current_user: models.User = Depends(get_current_user_optional)
                     ):
    # If already logged in via cookie/header, redirect to dashboard
    # if not current_user:
    #     return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse("auth/login.html", {"request": request})

@auth_router.post("/api/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Login endpoint - accepts form data"""
    # If no DB configured, do not allow login
    # if not settings.DATABASE_URL:
    #     return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": "Authentication disabled: no database configured"})
    #
    # user = authenticate_user(db, username, password)
    # if not user:
    #     # Check if this is an AJAX request
    #     accept = request.headers.get("accept", "")
    #     if "application/json" in accept:
    #         return JSONResponse(
    #             status_code=status.HTTP_401_UNAUTHORIZED,
    #             content={"detail": "Invalid username or password"}
    #         )
    #     # For form submissions, redirect back to login with error
    #     return RedirectResponse(url="/login?error=invalid_credentials", status_code=status.HTTP_302_FOUND)
    #
    # # Create access token
    # access_token = create_access_token(data={"sub": user.username})
    #
    # # Determine response type (JSON for AJAX, redirect for form)
    # accept = request.headers.get("accept", "")
    # if "application/json" in accept:
    #     body = {"redirect": "/dashboard"}
    #     if settings.DEBUG:
    #         body["token"] = access_token
    #     response = JSONResponse(status_code=status.HTTP_200_OK, content=body)
    # else:
    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)

    # response.set_cookie(
    #     key="access_token",
    #     value=access_token,
    #     httponly=settings.COOKIE_HTTPONLY,
    #     secure=settings.COOKIE_SECURE,
    #     samesite=settings.COOKIE_SAMESITE,
    #     max_age=settings.ACCESS_TOKEN_EXPIRE_HOURS * 3600
    # )

    return response



@auth_router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    # If already logged in, redirect to dashboard
    try:
        from app.core.security import get_current_user
        from app.database import get_db
        db = get_db()
        current_user = get_current_user(request, None, db)
        if current_user:
            return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)
    except:
        pass  # User not authenticated, show register page
    
    return templates.TemplateResponse("auth/register.html", {"request": request})


@auth_router.post("/api/register")
async def register(
    request: Request,
    email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form("user"),
    is_active: bool = Form(True),
    db: Session = Depends(get_db)
):
    """Register endpoint - accepts form data"""
    # Registration requires a database
    if not settings.DATABASE_URL:
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": "Registration disabled: no database configured"})

    # Validate role name (this app maps names to role ids elsewhere)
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
            role_ids=[],
            active=is_active
        )

        user = create_user(db, user_data)

        # Assign the selected role to the user (if it exists)
        from app.role import get_role_by_name, assign_roles_to_user
        role_obj = get_role_by_name(db, role)
        if role_obj:
            assign_roles_to_user(db, user.id, [role_obj.id])

        # Assign default pages after role assignment
        from app.utils.page_permissions import assign_default_pages_to_user
        assign_default_pages_to_user(db, user.id, role_obj.name if role_obj else user.role)

        access_token = create_access_token(data={"sub": user.username})

        # Respond depending on request type (AJAX vs form)
        accept = request.headers.get("accept", "")
        if "application/json" in accept:
            response = JSONResponse(status_code=status.HTTP_200_OK, content={"message": "User successfully registered", "redirect": "/dashboard"})
        else:
            response = RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)

        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=settings.COOKIE_HTTPONLY,
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
            max_age=settings.ACCESS_TOKEN_EXPIRE_HOURS * 3600
        )
        return response
    except Exception as e:
        raise ValidationError(str(e))


@auth_router.get("/logout")
async def logout():
    """Logout endpoint"""
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")
    return response

# Helper function for authentication
#def get_current_user(
#    credentials: HTTPBasicCredentials = Depends(security),
#    db: Session = Depends(get_db)
#):
#    user = authenticate_user(db, credentials.username, credentials.password)
#    if not user:
#        raise HTTPException(
#            status_code=status.HTTP_401_UNAUTHORIZED,
#            detail="Incorrect username or password",
#            headers={"WWW-Authenticate": "Basic"},
#        )
#    return user

#from app.database import SessionLocal, engine, get_db
#from app.crud import authenticate_user
#from app import schemas, crud
# Create tables
# models.Base.metadata.create_all(bind=engine)

#@app.post("/users/", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
#def create_new_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
#    db_user = crud.get_user_by_email(db, email=user.email)
#    if db_user:
#        raise HTTPException(status_code=400, detail="Email already registered")
    
#    db_user = crud.get_user_by_username(db, username=user.username)
#    if db_user:
#        raise HTTPException(status_code=400, detail="Username already taken")
    
#    return crud.create_user(db=db, user=user)



#@app.get("/users/", response_model=List[schemas.UserResponse])
#def read_users(
#    skip: int = 0,
#    limit: int = 100,
#    db: Session = Depends(get_db),
#    current_user: models.User = Depends(get_current_user)
#):
#    users = crud.get_users(db, skip=skip, limit=limit)
#    return users

#@app.get("/users/{user_id}", response_model=schemas.UserResponse)
#def read_user(
#    user_id: int,
#    db: Session = Depends(get_db),
#    current_user: models.User = Depends(get_current_user)
#):
#    db_user = crud.get_user(db, user_id=user_id)
#    if db_user is None:
#        raise HTTPException(status_code=404, detail="User not found")
#    return db_user

#@app.put("/users/{user_id}", response_model=schemas.UserResponse)
#def update_user(
#    user_id: int,
#    user_update: schemas.UserUpdate,
#    db: Session = Depends(get_db),
#    current_user: models.User = Depends(get_current_user)
#):
#    # Only allow users to update themselves or admins
#    if current_user.id != user_id and not current_user.is_admin:
#        raise HTTPException(status_code=403, detail="Not enough permissions")
    
#    db_user = crud.update_user(db, user_id, user_update)
#    if db_user is None:
#        raise HTTPException(status_code=404, detail="User not found")
#    return db_user

#@app.delete("/users/{user_id}")
#def delete_user(
#    user_id: int,
#    db: Session = Depends(get_db),
#    current_user: models.User = Depends(get_current_user)
#):
#    # Only allow admins or self-deletion
#    if current_user.id != user_id and not current_user.is_admin:
#        raise HTTPException(status_code=403, detail="Not enough permissions")
    
#    db_user = crud.delete_user(db, user_id)
#    if db_user is None:
#        raise HTTPException(status_code=404, detail="User not found")
#    return {"message": "User deleted successfully"}