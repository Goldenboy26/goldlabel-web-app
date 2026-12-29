"""SQLAlchemy ORM models for marketplace OTMF tracking.

IMPORTANT: Change the Base import below to the exact same declarative Base
used by your existing MappingProfile and MappingField models. Do not create a
second declarative_base() here; Alembic must see all tables in one metadata.
"""

import uuid

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    Index,
    String,
    UniqueConstraint,
    Unicode,
    func,
)
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import relationship

# Replace this import only if your MappingProfile imports Base from elsewhere.
from app.database import Base


class OTMFCounter(Base):
    __tablename__ = "OTMF_Counter"
    __table_args__ = (
        CheckConstraint("LastNumber >= 0", name="CK_OTMF_Counter_LastNumber"),
        {"schema": "dbo"},
    )

    counter_key = Column("CounterKey", String(30), primary_key=True)
    last_number = Column("LastNumber", BigInteger, nullable=False)


class OTMFTransaction(Base):
    __tablename__ = "OTMF_Transaction"
    __table_args__ = (
        UniqueConstraint("OTMFNo", name="UQ_OTMF_Transaction_OTMFNo"),
        UniqueConstraint(
            "Platform",
            "SourceOrderNo",
            "CardCode",
            name="UQ_OTMF_Transaction_Source",
        ),
        CheckConstraint(
            "Status IN ('CONVERTED', 'READY_FOR_SAP', 'UPLOADED_TO_SAP', 'FAILED_SAP_UPLOAD')",
            name="CK_OTMF_Transaction_Status",
        ),
        {"schema": "dbo"},
    )

    id = Column("Id", BigInteger, Identity(start=1, increment=1), primary_key=True)
    otmf_no = Column("OTMFNo", BigInteger, nullable=False)
    batch_id = Column(
        "BatchId", UNIQUEIDENTIFIER(), nullable=False, default=uuid.uuid4
    )
    platform = Column("Platform", String(20), nullable=False)
    source_order_no = Column("SourceOrderNo", Unicode(100), nullable=False)
    card_code = Column("CardCode", Unicode(50), nullable=False)
    customer_name = Column("CustomerName", Unicode(200), nullable=True)
    original_file_name = Column("OriginalFileName", Unicode(260), nullable=True)
    status = Column("Status", String(30), nullable=False, default="CONVERTED")
    created_by = Column("CreatedBy", Unicode(100), nullable=True)
    created_at = Column(
        "CreatedAt", DateTime, nullable=False, server_default=func.sysdatetime()
    )
    sap_doc_entry = Column("SAPDocEntry", Integer, nullable=True)
    sap_doc_num = Column("SAPDocNum", Integer, nullable=True)
    sap_uploaded_at = Column("SAPUploadedAt", DateTime, nullable=True)
    error_message = Column("ErrorMessage", Unicode(2000), nullable=True)

    histories = relationship(
        "OTMFTransactionHistory",
        back_populates="transaction",
        order_by="OTMFTransactionHistory.created_at",
    )


class OTMFTransactionHistory(Base):
    __tablename__ = "OTMF_TransactionHistory"
    __table_args__ = (
        Index(
            "IX_OTMF_History_Transaction_CreatedAt",
            "TransactionId",
            "CreatedAt",
        ),
        {"schema": "dbo"},
    )

    id = Column("Id", BigInteger, Identity(start=1, increment=1), primary_key=True)
    transaction_id = Column(
        "TransactionId",
        BigInteger,
        ForeignKey("dbo.OTMF_Transaction.Id", name="FK_OTMF_History_Transaction"),
        nullable=False,
    )
    status = Column("Status", String(30), nullable=False)
    remarks = Column("Remarks", Unicode(1000), nullable=True)
    created_by = Column("CreatedBy", Unicode(100), nullable=True)
    created_at = Column(
        "CreatedAt", DateTime, nullable=False, server_default=func.sysdatetime()
    )

    transaction = relationship("OTMFTransaction", back_populates="histories")
