from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models import models
from backend.database import engine
from app.routers import supermarket as sp_route

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

origins = [
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router=sp_route.supermarket, tags=["Supermarket"])
