from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.templating import Jinja2Templates
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy.orm import Session


security = HTTPBasic()
auth_router = APIRouter()
templates = Jinja2Templates(directory="src")

@auth_router.get("/", name="login")
async def home(request: Request):
    return templates.TemplateResponse(
        "auth/login.html",
        {"request": request}
    )



#def get_current_user(
#    credentials: HTTPBasicCredentials = Depends(security),
#    db: Session = Depends(get_db)
#):
#    user = authenticate_user(db, credentials.username, credentials.password)
#    if not user:
#        raise HTTPException(
#            status_code=status.HTTP_401_UNAUTHORIZED,
#            detail="Invalid credentials",
#            headers={"WWW-Authenticate": "Basic"},
#        )
#    return user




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