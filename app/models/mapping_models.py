import uuid
from typing import Optional, List

from sqlalchemy import Column, String, Boolean, Text, DateTime, func, ForeignKey
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import relationship
from pydantic import BaseModel

from app.database import Base
from app.models import otmf_models

# ============================================================
# ORM models
# ============================================================

class MappingProfile(Base):
    __tablename__ = "MappingProfile"
    __table_args__ = {"schema": "dbo"}

    id = Column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    platform = Column(String(50), nullable=False)          # 'SM', 'EVER', 'ULTRAMEGA', 'ALFAMART', ...
    format = Column(String(20), nullable=False)             # 'xml', 'excel', 'csv', 'zip_xml'
    version_label = Column(String(100), nullable=False)     # 'v1', 'v2', '2026-09-sap-export'
    is_active = Column(Boolean(), default=True)
    detection_rules = Column(Text, nullable=True)           # JSON string, see mapping_engine.detect_profile
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.getdate())
    updated_at = Column(DateTime, nullable=False, server_default=func.getdate())

    fields = relationship("MappingField", back_populates="profile", cascade="all, delete-orphan")


class MappingField(Base):
    __tablename__ = "MappingField"
    __table_args__ = {"schema": "dbo"}

    id = Column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    mapping_profile_id = Column(UNIQUEIDENTIFIER(), ForeignKey("dbo.MappingProfile.id"), nullable=False)
    internal_field = Column(String(100), nullable=False)    # canonical name converter code uses, e.g. 'article_code'
    source_field = Column(String(150), nullable=False)      # tag/column name in this file version, e.g. 'ArticleCode'
    field_role = Column(String(20), nullable=False, default="body_field")  # 'header_key' | 'body_field' | 'footer_field'
    required = Column(Boolean(), default=False)
    transform = Column(String(50), nullable=True)           # 'strip_commas', 'date_mmddyyyy_to_iso', None
    created_at = Column(DateTime, nullable=False, server_default=func.getdate())
    updated_at = Column(DateTime, nullable=False, server_default=func.getdate())

    profile = relationship("MappingProfile", back_populates="fields")



# ============================================================
# Pydantic schemas
# ============================================================

class MappingFieldCreate(BaseModel):
    internal_field: str
    source_field: str
    field_role: str = "body_field"   # 'header_key' | 'body_field' | 'footer_field'
    required: bool = False
    transform: Optional[str] = None


class MappingFieldResponse(MappingFieldCreate):
    id: str
    mapping_profile_id: str

    class Config:
        from_attributes = True


class MappingProfileCreate(BaseModel):
    platform: str
    format: str
    version_label: str
    is_active: bool = True
    detection_rules: Optional[str] = None   # JSON string, e.g. '{"require_tags": ["PONo", "ArticleCode"]}'
    notes: Optional[str] = None


class MappingProfileResponse(MappingProfileCreate):
    id: str

    class Config:
        from_attributes = True


class MappingProfileWithFields(MappingProfileResponse):
    fields: List[MappingFieldResponse] = []
