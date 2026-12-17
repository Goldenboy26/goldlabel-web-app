# from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
# from sqlalchemy.sql import func
# from app.database import Base
#
# class Product(Base):
#     __tablename__ = "products"
#     id = Column(Integer, primary_key=True, index=True)
#     name = Column(String, index=True, nullable=False)
#     description = Column(String)
#     price = Column(Float, nullable=False)
#     stock = Column(Integer, default=0)
#     is_available = Column(Boolean, default=True)
#     category = Column(String, index=True)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())