from sqlalchemy import Column, String
from sqlalchemy.orm import relationship, foreign

from app.database import BaseSap

class CRD1(BaseSap):
    __tablename__ = "CRD1"
    __table_args__ = {"schema": "dbo"}

    CardCode = Column(String(15), primary_key=True)
    Address = Column(String(50), primary_key=True)


class OCRD(BaseSap):
    __tablename__ = "OCRD"
    __table_args__ = {"schema": "dbo"}

    CardCode = Column(String(15), primary_key=True)
    CardName = Column(String(200), nullable=False)

    # One OCRD -> Many CRD1
    addresses = relationship(
        "CRD1",
        primaryjoin=lambda: (
            OCRD.CardCode == foreign(CRD1.CardCode)
        ),
        viewonly=True,
        lazy="select"
    )



class OITM(BaseSap):
    __tablename__ = "OITM"
    __table_args__ = {"schema": "dbo"}

    ItemCode = Column(String(50),  primary_key=True, nullable=False)
    ItemName = Column(String(200), nullable=True)
