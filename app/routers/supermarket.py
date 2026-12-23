from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy import or_
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, selectinload
from fastapi.responses import JSONResponse
from app.database import get_db, SessionLocal, SessionSapLocal, get_sap_db
from app.models.models import SupermarketMapping, SupermarketMappingCreate, SupermarketMappingResponse
from app.models.sap_models import OCRD, OITM
from converter.customers_map import SM_STORES, WALTERMART_STORES, ULTRAMEGA_STORES, \
    SUPER_8, SUY_SING_STORES, EVER_PLUS_STORES

supermarket = APIRouter(prefix="/api", tags=["Supermarket"])


@supermarket.get("/business-partners")
def get_business_partners(
    db: Session = Depends(get_sap_db)
):
    card_codes = [
        "C20-00534",
        "C16-12280",
        "C16-12278",
        "C16-12279",
        "C16-12092",
        "C24-02245",
        "C24-02244",
        "C20-00468",
        "C13-09506",
        "C14-10364",
        "C14-10752",
        "C19-00234"
    ]

    bp_list = (
        db.query(OCRD)
        .options(selectinload(OCRD.addresses))
        .filter(OCRD.CardCode.in_(card_codes))
        .all()
    )

    return [
        {
            "CardCode": bp.CardCode,
            "CardName": bp.CardName,
            "Addresses": [
                {
                    "Address": address.Address,
                }
                for address in bp.addresses
            ]
        }
        for bp in bp_list
    ]

@supermarket.get("/sap-items")
def get_business_partners(
    db: Session = Depends(get_sap_db)
):
    item_list = (
        db.query(OITM)
        .filter(
            or_(
                OITM.ItemCode.contains("-I"),
                OITM.ItemCode.contains("(E)"),
                OITM.ItemCode.contains("CT-GPD04-RM/RS"),
                OITM.ItemCode.contains("DSFC")
            ),
            or_(
                OITM.ItemName.contains("MILKITA"),
                OITM.ItemName.contains("Delicious"),
                OITM.ItemName.contains("SUPER")
            )
        )
        .all()
    )

    return [
        {
            "ItemCode": item.ItemCode,
            "ItemName": item.ItemName,
        }  for item in item_list
    ]


# This is only for initializing the already made mapping
@supermarket.get("/init-mapping")
async def initialized_data(db: Session = Depends(get_db)):
    try:
        session = SessionLocal()
        mapping_arr = []
        for key_map, sm in SM_STORES.items():
            mapping_arr.append(SupermarketMapping(
                market="SM",
                key_map=key_map,
                cardcode = sm.get("CardCode"),
                cardname = sm.get("CardName"),
                address = None,
                warehouse = sm.get("Warehouse"),
                itemwarehouse = sm.get("ItemWarehouse"),
                shiptocode = None
            ))

        for key_map, wtm in WALTERMART_STORES.items():
            mapping_arr.append(SupermarketMapping(
                market="WTM",
                key_map=key_map,
                cardcode = key_map,
                cardname = wtm
            ))

        for key_map, utmg in ULTRAMEGA_STORES.items():
            mapping_arr.append(SupermarketMapping(
                market="UTMG",
                key_map=key_map,
                cardcode = utmg.get("CardCode"),
                cardname = utmg.get("CardName"),
                shiptocode = utmg.get("ShipToCode"),
            ))

        for key_map, sysng in SUY_SING_STORES.items():
            mapping_arr.append(SupermarketMapping(
                market="SYSNG",
                key_map=key_map,
                cardname = sysng,
            ))

        for key_map, ever in EVER_PLUS_STORES.items():
            mapping_arr.append(SupermarketMapping(
                market="EVER",
                key_map=key_map,
                cardcode=key_map,
                cardname = ever,
            ))

        for key_map, super8 in SUPER_8.items():
            mapping_arr.append(SupermarketMapping(
                market="SUPER8",
                key_map=key_map,
                cardcode=super8.get('cardcode'),
                cardname=super8.get('cardname'),
                address=super8.get('address')
            ))

        if not mapping_arr:
            return

        session.add_all(mapping_arr)
        session.commit()

        return {
            "message": "Database is healthy",
            "result": mapping_arr
        }
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is not reachable")


@supermarket.get("/supermarket")
def get_supermarket(market: Optional[str] = Query(''), db: Session = Depends(get_db)):
    try:
        supermarket_mapping = tuple()

        if not market:
            supermarket_mapping = (
                db.query(SupermarketMapping)
                .order_by(SupermarketMapping.updated_at.desc())
                .all()
            )
        else:
            supermarket_mapping = (
                db.query(SupermarketMapping)
                .filter(SupermarketMapping.market == market.upper())
                .order_by(SupermarketMapping.updated_at.desc())
                .all()
            )

        return supermarket_mapping

    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is unreachable")

@supermarket.post("/supermarket", response_model=SupermarketMappingResponse, status_code=201)
async def create_mapping(data: SupermarketMappingCreate, db: Session = Depends(get_db)):
    try:
        mapping = SupermarketMapping(
            market=data.market,
            key_map=data.key_map,
            cardcode=data.cardcode,
            cardname=data.cardname,
            address=data.address,
            warehouse=data.warehouse,
            itemwarehouse=data.itemwarehouse,
            shiptocode=data.shiptocode,
            is_active=data.is_active
        )

        db.add(mapping)
        db.commit()
        db.refresh(mapping)

        return JSONResponse(
            status_code=201,
            content={"msg": "Created Successfully", "mapping": jsonable_encoder(mapping)}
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

        mapping.key_map = data.key_map
        mapping.market = data.market
        mapping.cardcode = data.cardcode
        mapping.cardname = data.cardname
        mapping.address = data.address
        mapping.warehouse = data.warehouse
        mapping.itemwarehouse = data.itemwarehouse
        mapping.shiptocode = data.shiptocode
        mapping.is_active = data.is_active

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