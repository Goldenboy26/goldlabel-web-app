from datetime import datetime
import random

from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import models, crud
from app.core.security import get_current_user
from app.database import get_db
from app.schemas.user import UserResponse

ui_router = APIRouter()
templates = Jinja2Templates(directory="src")


@ui_router.get("/dashboard", name="dashboard")
async def dashboard(
    request: Request,
    # current_user: models.User = Depends(get_current_user),
    # db: Session = Depends(get_db)
):
    """Dashboard - requires page access permission"""

    # Check page access (dashboard should be assigned to all users)
    # from app.core.security import require_page_access
    # page_checker = require_page_access("/dashboard")
    #
    # page_checker(current_user, db)
    # Eagerly load roles for template rendering
    # from sqlalchemy.orm import joinedload
    # current_user = db.query(models.User).options(joinedload(models.User.roles)).filter(models.User.id == current_user.id).first()

    now = datetime.now()
    year = now.year

    # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()
    sample_data = [d for d in range(1, 11)]

    return templates.TemplateResponse(
        "authenticated_pages/index.html",
        {
            'request': request,
            'year': year,
            # 'user': user_safe,
            # 'accessible_pages': accessible_pages
        }
    )

@ui_router.get("/api/dashboard", name="api_dashboard")
async def api_dashboard(
    last_id: int = 0,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    print('Hi')
    data = crud.get_users_count(db)
    return jsonable_encoder(data)

@ui_router.get("/converter", name="converter")
async def converter_page(
    request: Request,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    from app.core.security import require_page_access
    # Check page access
    page_checker = require_page_access("/converter")
    page_checker(current_user, db)

    # Get user's accessible pages
    if current_user.has_role("admin"):
        accessible_pages = crud.get_pages(db, is_active=True)
    else:
        accessible_pages = crud.get_user_pages(db, current_user.id)

    user_safe = UserResponse.from_orm(current_user).dict()
    return templates.TemplateResponse(
        "authenticated_pages/converter.html",
        {
            "request": request,
            "user": user_safe,
            "accessible_pages": accessible_pages
        }
    )


@ui_router.get("/page{page_num}", name="dynamic_page")
async def dynamic_page_handler(
    page_num: str,
    request: Request,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Dynamic page handler for pages like /page1, /page2, etc."""
    page_path = f"/page{page_num}"

    # Check page access
    from app.core.security import require_page_access
    page_checker = require_page_access(page_path)
    page_checker(current_user, db)

    # Get the page info
    page = crud.get_page_by_path(db, page_path)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    if current_user.has_role("admin"):
        accessible_pages = crud.get_pages(db, is_active=True)
    else:
        accessible_pages = crud.get_user_pages(db, current_user.id)

    user_safe = UserResponse.from_orm(current_user).dict()
    return templates.TemplateResponse(
        "authenticated_pages/generic_page.html",
        {
            "request": request,
            "user": user_safe,
            "page": page,
            "accessible_pages": accessible_pages
        }
    )


## Product endpoints
#@app.post("/products/", response_model=schemas.ProductResponse, status_code=status.HTTP_201_CREATED)
#def create_product(
#    product: schemas.ProductCreate,
#    db: Session = Depends(get_db),
#    current_user: models.User = Depends(get_current_user)
#):
#    return crud.create_product(db=db, product=product)

#@app.get("/products/", response_model=List[schemas.ProductResponse])
#def read_products(
#    skip: int = 0,
#    limit: int = 100,
#    category: Optional[str] = None,
#    db: Session = Depends(get_db)
#):
#    products = crud.get_products(db, skip=skip, limit=limit, category=category)
#    return products

#@app.get("/products/{product_id}", response_model=schemas.ProductResponse)
#def read_product(product_id: int, db: Session = Depends(get_db)):
#    db_product = crud.get_product(db, product_id=product_id)
#    if db_product is None:
#        raise HTTPException(status_code=404, detail="Product not found")
#    return db_product

#@app.put("/products/{product_id}", response_model=schemas.ProductResponse)
#def update_product(
#    product_id: int,
#    product_update: schemas.ProductUpdate,
#    db: Session = Depends(get_db),
#    current_user: models.User = Depends(get_current_user)
#):
#    db_product = crud.update_product(db, product_id, product_update)
#    if db_product is None:
#        raise HTTPException(status_code=404, detail="Product not found")
#    return db_product

#@app.delete("/products/{product_id}")
#def delete_product(
#    product_id: int,
#    db: Session = Depends(get_db),
#    current_user: models.User = Depends(get_current_user)
#):
#    if not current_user.is_admin:
#        raise HTTPException(status_code=403, detail="Admin access required")
    
#    db_product = crud.delete_product(db, product_id)
#    if db_product is None:
#        raise HTTPException(status_code=404, detail="Product not found")
#    return {"message": "Product deleted successfully"}

## Authentication endpoint
#@app.post("/login")
#def login(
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
#    return {
#        "message": "Login successful",
#        "user": {
#            "id": user.id,
#            "username": user.username,
#            "email": user.email,
#            "is_admin": user.is_admin
#        }
#    }