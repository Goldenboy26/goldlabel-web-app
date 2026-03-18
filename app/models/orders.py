import datetime

from pydantic import BaseModel

from app.models.documentlines import DocumentLines


class Orders(BaseModel):
    DocEntry: str
    DocNum: str
    DocDate: datetime.datetime
    DocDueDate: datetime.datetime
    CardCode: str
    CardName: str
    DocumentLines: list[DocumentLines]
