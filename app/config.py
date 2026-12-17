from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DB_HOSTNAME: str = f"192.168.1.8\\MSSQLSERVER2019"
    DB_USER: str = "sa"
    DB_PASSWORD: str = "Xti8938888"
    DB_NAME: str = "GoldLabelWeb"

    DB_SAP_HOSTNAME: str = f"192.168.1.8\\MSSQLSERVER2019"
    DB_SAP_USER: str = "sa"
    DB_SAP_PASSWORD: str = "Xti8938888"
    DB_SAP_NAME: str = "GLRI_PROD1"

    # class Config:
    #     env_file = ".env"

settings = Settings()