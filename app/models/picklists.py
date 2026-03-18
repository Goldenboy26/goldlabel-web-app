from pydantic import BaseModel


class PickListsLines(BaseModel):
    AbsoluteEntry: int
    LineNumber: int = 0
    OrderEntry: int = 0
    OrderRowID: int = 0
    PickStatus: str | None = 0
    ReleasedQuantity: float = 0
    PreviouslyReleasedQuantity: float = 0
    PickedQuantity: float = 0
    BaseObjectType: int = 0
    DocNum: int = 0
    CardCode: str | None = None
    CardName: str | None = None
    SalesEmployee: int = -1
    ItemCode: str | None = None
    Description: str | None = None
    WarehouseCode: str | None = None
    UoMCode: str | None = None
    OpenQty: float | None = 0
    PickQty: float | None = 0


class Picklist(BaseModel):
    Absoluteentry: int
    Name: str
    OwnerCode: int
    OwnerName: str | None = None
    PickDate: str
    Remarks: str | None = None
    ObjectType: str | None = None
    UseBaseUnits: str | None = None
    U_market_customer: str | None = None
    PickListsLines: list[PickListsLines]