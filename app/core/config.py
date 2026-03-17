"""
Application configuration management.
Centralizes all environment variables and settings.
"""
import os
from functools import lru_cache
from typing import ClassVar

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "Gold Label Converter"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUGGING", "False").lower() in ["true", 1, '1']
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24
    
    # CORS
    raw_cors: ClassVar[str] = os.getenv("CORS_ORIGINS", "")
    CORS_ORIGINS: list[str] = [c.strip() for c in raw_cors.split(",") if c.strip()] if raw_cors else []
    
    COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "").lower() == True or os.getenv("COOKIE_SECURE", "").lower() == True
    COOKIE_HTTPONLY: bool = True
    COOKIE_SAMESITE: str = "lax"
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # File Upload
    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", "10485760"))
    ALLOWED_EXTENSIONS: list[str] = [".xlsx", ".xls", ".csv", ".xml", ".zip"]
    
    # SAP B1 Service Layer Configuration
    SAP_SERVICE_LAYER_URL: str = os.getenv("SAP_SERVICE_LAYER_URL", "")
    SAP_USERNAME: str = os.getenv("SAP_USERNAME", "manager")
    SAP_PASSWORD: str = os.getenv("SAP_PASSWORD", "")
    SAP_COMPANYDB: str = os.getenv("SAP_COMPANYDB", "")
    SAP_VERIFY_SSL: bool = os.getenv("SAP_VERIFY_SSL", "").lower() != "false"
    
    # Docs
    API_DOCS: bool = os.getenv("API_DOCS", "False") in ["True", "true", 1]

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance and validate critical security settings."""
    s = Settings()

    if not s.COOKIE_SECURE and not s.DEBUG:
        s.COOKIE_SECURE = True
    if not s.SECRET_KEY and not s.DEBUG:
        raise RuntimeError("SECRET_KEY must be set in environment for production")
    if isinstance(s.CORS_ORIGINS, str):
        s.CORS_ORIGINS = [o.strip() for o in s.CORS_ORIGINS.split(",") if o.strip()]
    return s


settings = get_settings()

