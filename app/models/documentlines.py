import datetime
import decimal

from pydantic import BaseModel


class DocumentLines(BaseModel):
    LineNum: int
    ItemCode: str
    ItemDescription: str
    Quantity: int = 0
    ShipDate: datetime.datetime | None = None
    Price: decimal.Decimal = 0.0
    Currency: str | None = None
    WarehouseCode: str | None = None
    SalesPersonCode: int = -1
    AccountCode: str
    UseBaseUnits: str
    Weight1: int= 0
    Weight2: int = 0
    BaseEntry: str | None = None
    Address: str | None = None
    PickStatus: str | None = None
    PickQuantity: int = 0
    PickListIdNumber: str = 0
    FreeText: str
    UoMCode: str
    InventoryQuantity: int = 0
    RemainingOpenInventoryQuantity: int
    ParentLineNum: int = 0
    GrossTotal: int = 0
    GrossTotalSC: int = 0
    ShipToCode: str | None = None
    ShipToDescription: str | None = None
    OwnerCode : str | None = None
    ListNum: int = 0
    U_DiscRmrks: str | None = None
    U_d_rmrk_1: int = 0
    U_d_rmrk_2: int = 0
    U_u_d_rmrk_2: int = 0
