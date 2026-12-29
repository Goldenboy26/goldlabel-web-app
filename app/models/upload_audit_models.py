from sqlalchemy import (
    Column, Integer, String, BigInteger,
    DateTime, Text, func
)
from app.database import Base

class UploadHistory(Base):
    __tablename__ = "upload_history"

    id = Column(Integer, primary_key=True, index=True)

    hostname = Column(String(255), index=True)
    client_ip = Column(String(45))

    filename = Column(String(255), nullable=False)
    converter = Column(String(80), nullable=False)

    file_size = Column(BigInteger)

    status = Column(
        String(20),
        nullable=False,
        default="PROCESSING"
    )

    message = Column(Text)

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now()
    )