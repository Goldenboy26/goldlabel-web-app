from sqlalchemy import Table, Column, Integer, ForeignKey, DateTime, func
from app.database import Base

user_page_permissions = Table(
    "user_page_permissions",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("page_id", Integer, ForeignKey("pages.id", ondelete="CASCADE"), primary_key=True),
    Column("created_at", DateTime, default=func.now()),
    extend_existing=True
)
