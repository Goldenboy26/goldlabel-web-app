import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

from app.config import settings

load_dotenv()

def create_get_db(URL: str):
    engine = create_engine(URL, echo=False)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    Base = declarative_base()

    def get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()
    return get_db, SessionLocal, Base

DATABASE_URL = (
    f"mssql+pyodbc://{settings.DB_USER}:{settings.DB_PASSWORD}"
    f"@{settings.DB_HOSTNAME}/{settings.DB_NAME}"
    f"?driver=ODBC+Driver+17+for+SQL+Server"
)

DATABASE_URL_SAP = (
    f"mssql+pyodbc://{settings.DB_SAP_USER}:{settings.DB_SAP_PASSWORD}"
    f"@{settings.DB_SAP_HOSTNAME}/{settings.DB_SAP_NAME}"
    f"?driver=ODBC+Driver+17+for+SQL+Server"
)
get_db, SessionLocal, Base = create_get_db(DATABASE_URL)
get_sap_db, SessionSapLocal, BaseSap = create_get_db(DATABASE_URL_SAP)
