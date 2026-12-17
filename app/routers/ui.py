from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from datetime import datetime
#from app.routers.auth import get_current_user

ui_router = APIRouter(
     #dependencies=[Depends(get_current_user)]
)
templates = Jinja2Templates(directory="src")

@ui_router.get("/dashboard", name="dashboard")
async def home(request: Request, #current_user = Depends(get_current_user)
               ):
    now = datetime.now()
    year = now.year

    return templates.TemplateResponse(
        "index.html",
        {"request": request, 'year': year
         #, 'user': current_user 
        }
    )

@ui_router.get("/converter", name="converter")
async def home(request: Request):
    return templates.TemplateResponse(
        "converter.html",
        {"request": request}
    )


@ui_router.get("/mapping", name="mapping")
async def home(request: Request):
    return templates.TemplateResponse(
        "mapping.html",
        {"request": request}
    )

@ui_router.get("/row-mapping", name="row-mapping")
async def home(request: Request):
    return templates.TemplateResponse(
        "row-mapping.html",
        {"request": request}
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