import uuid
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Column, String, Boolean, Text, DateTime, func, Numeric
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER

from app.database import Base

class SupermarketMappingRows(Base):
    __tablename__ = "SupermarketMappingRows"
    __table_args__ = {"schema": "dbo"}
    id = Column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    sku_at_adre = Column(String(50), nullable=True)
    market = Column(String(254), nullable=False)
    key_map = Column(String(254), nullable=False)
    platform_item_code = Column(String(150), nullable=True)
    platform_item_name = Column(String(255), nullable=True)
    unit_price = Column(String(150), nullable=True)
    special_price = Column(String(150), nullable=True)
    regular_discount = Column(Numeric(10, 4), nullable=True)
    regular_discount_remarks = Column(String(10), nullable=True)
    regular_discount_2 = Column(Numeric(10, 4), nullable=True)
    regular_discount_remarks_2 = Column(String(10), nullable=True)
    special_discount = Column(Numeric(10, 4), nullable=True)
    is_active = Column(Boolean(), default=True)
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.getdate()
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.getdate()
    )

class SupermarketMapping(Base):
    __tablename__ = "SupermarketMapping"
    __table_args__ = {"schema": "dbo"}
    id = Column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    market = Column(String(254), nullable=False)
    key_map = Column(String(150), nullable=False)
    cardcode = Column(String(150), nullable=True)
    cardname = Column(String(150), nullable=True)
    address = Column(Text, nullable=True)
    warehouse = Column(String(150), nullable=True)
    itemwarehouse = Column(String(20), nullable=True)
    shiptocode = Column(String(254), nullable=True)
    is_active = Column(Boolean(), default=True)
    created_at = Column(
            DateTime,
            nullable=False,
            server_default=func.getdate()
        )
    updated_at = Column(
            DateTime,
            nullable=False,
            server_default=func.getdate()
        )

    def __init__(self, market, key_map, cardcode = None, cardname = None, address = None, warehouse = None, itemwarehouse = None, shiptocode = None, is_active = 1, created_at = None, updated_at = None):
        self.market = market
        self.key_map = key_map
        self.cardcode = cardcode
        self.cardname = cardname
        self.address = address
        self.warehouse = warehouse
        self.itemwarehouse = itemwarehouse
        self.shiptocode = shiptocode
        self.is_active = is_active
        self.created_at = created_at
        self.updated_at = updated_at

class SupermarketMappingCreate(BaseModel):
    market: str
    key_map: str
    cardcode: Optional[str] = None
    cardname: Optional[str] = None
    address: Optional[str] = None
    warehouse: Optional[str] = None
    itemwarehouse: Optional[str] = None
    shiptocode: Optional[str] = None
    is_active: bool = True


class SupermarketMappingResponse(BaseModel):
    id: str
    market: str
    key_map: str
    cardcode: str
    cardname: str
    address: str
    warehouse: str
    itemwarehouse: str
    shiptocode: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class SupermarketMappingRowsCreate(BaseModel):
    market: str
    key_map: str
    sku_at_adre: Optional[str] = None
    platform_item_code: Optional[str] = None
    platform_item_name: Optional[str] = None
    unit_price: Optional[str] = None
    special_price: Optional[str] = None
    regular_discount: Optional[float] = None
    regular_discount_remarks: Optional[str] = None
    regular_discount_2: Optional[float] = None
    regular_discount_remarks_2: Optional[str] = None
    special_discount: Optional[float] = None
    is_active: Optional[bool] = True

class SupermarketMappingRowsResponse(SupermarketMappingRowsCreate):
    id: str

    class Config:
        from_attributes = True

        # class Note(Base):
#     __tablename__ = "notes"
#
#     id = Column(
#         UNIQUEIDENTIFIER(),
#         primary_key=True,
#         default=uuid.uuid4
#     )
#
#     title = Column(
#         String(255),
#         nullable=False,
#         unique=True
#     )
#
#     content = Column(
#         Text,
#         nullable=False
#     )
#
#     category = Column(
#         String,
#         nullable=True
#     )
#
#     published = Column(
#         Boolean,
#         nullable=False,
#         default=True
#     )
#
#     created_at = Column(
#         DateTime,
#         nullable=False,
#         server_default=func.getdate()
#     )
#
#     updated_at = Column(
#         DateTime,
#         nullable=True,
#         onupdate=func.getdate()
#     )