from sqlalchemy import Column, String, DateTime, Integer, Numeric
from sqlalchemy.orm import relationship, foreign

from app.database import BaseSap

class CRD1(BaseSap):
    __tablename__ = "CRD1"
    __table_args__ = {"schema": "dbo"}

    CardCode = Column(String(15), primary_key=True)
    Address = Column(String(50), primary_key=True)
    Street = Column(String(255), primary_key=True)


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
    UpdateDate = Column(DateTime)
    SellItem = Column(String(1), nullable=True)
    Prices = relationship(
        "ITM1",
        primaryjoin=lambda: OITM.ItemCode == foreign(ITM1.ItemCode),
        viewonly=True,
        lazy="select"
    )

class ITM1(BaseSap):
    __tablename__ = "ITM1"
    __table_args__ = {"schema": "dbo"}

    ItemCode = Column(String(50), primary_key=True)
    PriceList = Column(Integer, primary_key=True)
    Price = Column(Numeric(19, 6))
    Currency = Column(String(3))

    PriceListInfo = relationship(
        "OPLN",
        primaryjoin=lambda: foreign(ITM1.PriceList) == OPLN.ListNum,
        viewonly=True,
        lazy="select"
    )

class OPLN(BaseSap):
    __tablename__ = "OPLN"
    __table_args__ = {"schema": "dbo"}

    ListNum = Column(Integer, primary_key=True)
    ListName = Column(String(100))