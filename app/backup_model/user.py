# from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
# from sqlalchemy.sql import func
# from sqlalchemy.orm import Mapped, mapped_column
# from app.database import Base
#
# from sqlalchemy import String, Boolean, DateTime, func
# from sqlalchemy.orm import Mapped, mapped_column
# from app.database import Base
#
# class User(Base):
#     __tablename__ = "users"
#
#     id: Mapped[int] = mapped_column(primary_key=True)
#
#     email: Mapped[str] = mapped_column(
#         String(255),
#         unique=True,
#         nullable=False,
#         index=True
#     )
#
#     username: Mapped[str] = mapped_column(
#         String(255),
#         unique=True,
#         nullable=False,
#         index=True
#     )
#
#     full_name: Mapped[str] = mapped_column(
#         String(255),
#         nullable=False
#     )
#
#     hashed_password: Mapped[str] = mapped_column(
#         String(255),
#         nullable=False
#     )
#
#     is_active: Mapped[bool] = mapped_column(
#         Boolean,
#         nullable=False,
#         server_default="1"
#     )
#
#     created_at: Mapped[DateTime] = mapped_column(
#         DateTime,
#         nullable=False,
#         server_default=func.getdate()
#     )
#
#     updated_at: Mapped[DateTime] = mapped_column(
#         DateTime,
#         nullable=True,
#         onupdate=func.getdate()
#     )
