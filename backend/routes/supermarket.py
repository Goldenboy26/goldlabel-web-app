from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse
from app.database import get_db, SessionLocal
from app.models.models import SupermarketMapping, SupermarketMappingCreate

supermarket = APIRouter(prefix="/api", tags=["Supermarket"])

@supermarket.get("/")
def root():
    return {"message": "Welcome"}

@supermarket.get("/supermarket")
def get_supermarket(market: Optional[str] = Query(''), db: Session = Depends(get_db)):
    try:
        supermarket_mapping = tuple()

        if not market:
            supermarket_mapping = (
                db.query(SupermarketMapping)
                .all()
            )
        else:
            supermarket_mapping = (
                db.query(SupermarketMapping)
                .filter(SupermarketMapping.market == market.upper())
                .all()
            )

        return supermarket_mapping

    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is unreachable")

def get_supermarket_sm(market: Optional[str] = Query('')):
    try:
        with SessionLocal() as db:
            supermarket_mapping = tuple()

            if not market:
                supermarket_mapping = (
                    db.query(SupermarketMapping)
                    .all()
                )
            else:
                supermarket_mapping = (
                    db.query(SupermarketMapping)
                    .filter(SupermarketMapping.market == market.upper())
                    .all()
                )

            return supermarket_mapping

    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is unreachable")

# This is only for initializing the already made mapping
@supermarket.get("/create-mapping")
async def db_healthchecker(db: Session = Depends(get_db)):
    try:
        session = SessionLocal()
        mapping_arr = []
        # for key_map, sm in SM_STORES.items():
            # mapping_arr.append(SupermarketMapping(
            #     market="SM",
            #     key_map=key_map,
            #     cardcode = sm.get("CardCode"),
            #     cardname = sm.get("CardName"),
            #     address = None,
            #     warehouse = sm.get("Warehouse"),
            #     itemwarehouse = sm.get("ItemWarehouse"),
            #     shiptocode = None
            # ))

        # for key_map, wtm in WALTERMART_STORES.items():
        #     mapping_arr.append(SupermarketMapping(
        #         market="WTM",
        #         key_map=key_map,
        #         cardcode = key_map,
        #         cardname = wtm
        #     ))

        # for key_map, utmg in ULTRAMEGA_STORES.items():
        #     mapping_arr.append(SupermarketMapping(
        #         market="UTMG",
        #         key_map=key_map,
        #         cardcode = utmg.get("CardCode"),
        #         cardname = utmg.get("CardName"),
        #         shiptocode = utmg.get("ShipToCode"),
        #     ))

        # for key_map, utmg in ULTRAMEGA_STORES.items():
        #     mapping_arr.append(SupermarketMapping(
        #         market="UTMG",
        #         key_map=key_map,
        #         cardcode = utmg.get("CardCode"),
        #         cardname = utmg.get("CardName"),
        #         shiptocode = utmg.get("ShipToCode"),
        #     ))

        # for key_map, sysng in SUY_SING_STORES.items():
        #     mapping_arr.append(SupermarketMapping(
        #         market="SYSNG",
        #         key_map=key_map,
        #         cardname = sysng,
        #     ))

        # for key_map, ever in EVER_PLUS_STORES.items():
        #     mapping_arr.append(SupermarketMapping(
        #         market="EVER",
        #         key_map=key_map,
        #         cardcode=key_map,
        #         cardname = ever,
        #     ))

        # for key_map, super8 in SUPER_8.items():
        #     mapping_arr.append(SupermarketMapping(
        #         market="SUPER8",
        #         key_map=key_map,
        #         cardcode=super8.get('cardcode'),
        #         cardname=super8.get('cardname'),
        #         address=super8.get('address')
        #     ))

        # mapping_row = SupermarketMappingRows(
        #     market="SM",
        #     key_map="20371585",
        #     platform_item_code = "DPC8Z(BX)",
        #     platform_item_name = "DELICIOUS Pancit Canton 227 G X 15",
        #     unit_price = "853.20",
        #     regular_discount = 10 / 100,
        #     regular_discount_remarks = '10%',
        #     is_active = 1
        # )
        if not mapping_arr:
            return

        # session.add_all(mapping_arr)
        # session.commit()

        return {
            "message": "Database is healthy",
            "result": mapping_arr
        }
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is not reachable")

@supermarket.post("/supermarket")
async def create_mapping(data: SupermarketMappingCreate, db: Session = Depends(get_db)):
    try :
        mapping = SupermarketMapping(
            market=data.market,
            key_map=data.key_map,
            cardcode=data.cardcode,
            cardname=data.cardname,
            address=data.address,
            warehouse=data.warehouse,
            itemwarehouse=data.itemwarehouse,
            shiptocode=data.shiptocode
        )
        
        db.add(mapping)
        db.commit()
        db.refresh(mapping)

        return JSONResponse(
                status_code=201,
                content={"msg": "Created Successfully 1"}
            )
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except Exception as e:
        print("Message Error: ", e)
        raise HTTPException(status_code=500, detail="Something went wrong")

@supermarket.put("/supermarket/{mapping_id}")
async def create_mapping(mapping_id: str, data: SupermarketMappingCreate, db: Session = Depends(get_db)):

    try:
        mapping = (
            db.query(SupermarketMapping)
            .filter(SupermarketMapping.id == mapping_id)
            .one_or_none()
        )

        if mapping is None:
            raise HTTPException(
                status_code=404,
                detail="Mapping not found"
            )
        mapping.market = data.market
        mapping.cardcode = data.cardcode
        mapping.cardname = data.cardname
        mapping.address = data.address
        mapping.warehouse = data.warehouse
        mapping.itemwarehouse = data.itemwarehouse
        mapping.shiptocode = data.shiptocode
        db.commit()
        db.refresh(mapping)

        return JSONResponse(
            status_code=201,
            content={"msg": "Updated Successfully", "id": str(mapping.id)}
        )
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print("Message Error: ", e)
        raise HTTPException(status_code=500, detail="Something went wrong")

@supermarket.delete("/supermarket/{mapping_id}")
async def delete_mapping(
    mapping_id: str,
    db: Session = Depends(get_db)
):
    try:
        mapping = (
            db.query(SupermarketMapping)
            .filter(SupermarketMapping.id == mapping_id)
            .one_or_none()
        )

        if mapping is None:
            raise HTTPException(
                status_code=404,
                detail="Mapping not found"
            )

        db.delete(mapping)
        db.commit()

        return JSONResponse(
            status_code=200,
            content={
                "msg": "Deleted Successfully"
            }
        )

    except OperationalError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database is not reachable"
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("Message Error:", e)

        raise HTTPException(
            status_code=500,
            detail="Something went wrong"
        )