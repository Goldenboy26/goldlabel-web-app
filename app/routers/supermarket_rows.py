from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models.models import (
    SupermarketMappingRows,
    SupermarketMappingRowsCreate,
    SupermarketMappingRowsResponse,
)
from converter.original_price import EVER_ITEMS, WALTERMART_ITEMS, SUPER8_ITEMS, SUY_SING_PRICE, ULTRAMEGA_ITEMS, \
    PUREGOLD_ITEMS, ALFAMART_PRICE, SM_PRICE, SHOPEE_PRICE

supermarket_rows = APIRouter(prefix="/api", tags=["Supermarket Rows"])


def get_price_rows(market: str):
    """Fetch all SupermarketMappingRows for a given market code."""
    try:
        with SessionLocal() as db:
            return (
                db.query(SupermarketMappingRows)
                .filter(SupermarketMappingRows.market == market.upper())
                .filter(SupermarketMappingRows.is_active == True)
                .all()
            )
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is unreachable")


def parse_shopee_entry(item_name: str, value):
    """
    Normalizes one SHOPEE_PRICE entry into unit_price / special_price.
    Handles both:
      - flat price:   "item name": "1848.000000"  (or a raw float)
      - tiered price: "item name": {"122.00": "regular", "110.00": "special"}
    """
    if isinstance(value, dict):
        tiers = {label: price for price, label in value.items()}
        regular_price = tiers.get("regular")
        special_price = tiers.get("special")
    else:
        regular_price = value
        special_price = None

    return {
        "unit_price": str(regular_price) if regular_price is not None else None,
        "special_price": str(special_price) if special_price is not None else None,
    }


@supermarket_rows.get("/init")
def initialized_data():
    try:
        with SessionLocal() as db:
            mapping_arr = []

            for key_map, ever in EVER_ITEMS.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="EVER",
                    platform_item_code=ever.get("platform_item_code"),
                    platform_item_name=ever.get("platform_item_name"),
                    unit_price=ever.get("unit_price"),
                    regular_discount=ever.get("regular_discount"),
                    regular_discount_remarks=ever.get("regular_discount_remarks"),
                ))

            for key_map, wtmt in WALTERMART_ITEMS.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="WTMT",
                    platform_item_code=wtmt.get("platform_item_code"),
                    platform_item_name=wtmt.get("platform_item_name"),
                    unit_price=wtmt.get("unit_price"),
                    regular_discount=wtmt.get("regular_discount"),
                    regular_discount_remarks=wtmt.get("regular_discount_remarks"),
                ))

            for key_map, spr8 in SUPER8_ITEMS.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="SPR8",
                    platform_item_code=spr8.get("platform_item_code"),
                    platform_item_name=spr8.get("platform_item_name"),
                    unit_price=spr8.get("unit_price"),
                    regular_discount=spr8.get("regular_discount"),
                    regular_discount_remarks=spr8.get("regular_discount_remarks"),
                ))

            for key_map, sysg in SUY_SING_PRICE.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="SYSG",
                    platform_item_code=sysg.get("platform_item_code"),
                    platform_item_name=sysg.get("platform_item_name"),
                    unit_price=sysg.get("unit_price"),
                    regular_discount=sysg.get("regular_discount"),
                    regular_discount_remarks=sysg.get("regular_discount_remarks"),
                    regular_discount_2=sysg.get("regular_discount_2"),
                    regular_discount_remarks_2=sysg.get("regular_discount_remarks_2"),
                ))

            for key_map, utmg in ULTRAMEGA_ITEMS.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="UTMG",
                    platform_item_code=utmg.get("platform_item_code"),
                    platform_item_name=utmg.get("platform_item_name"),
                    unit_price=utmg.get("unit_price"),
                    regular_discount=utmg.get("regular_discount"),
                    regular_discount_remarks=utmg.get("regular_discount_remarks"),
                ))

            for key_map, prgd in PUREGOLD_ITEMS.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="PRGD",
                    platform_item_code=prgd.get("platform_item_code"),
                    platform_item_name=prgd.get("platform_item_name"),
                    unit_price=prgd.get("unit_price"),
                    regular_discount=prgd.get("regular_discount"),
                    regular_discount_remarks=prgd.get("regular_discount_remarks"),
                ))

            for key_map, afmt in ALFAMART_PRICE.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="AFMT",
                    sku_at_adre=afmt.get("sku_at_adre"),
                    platform_item_code=afmt.get("platform_item_code"),
                    platform_item_name=afmt.get("platform_item_name"),
                    unit_price=afmt.get("unit_price"),
                    regular_discount=afmt.get("regular_discount"),
                    regular_discount_remarks=afmt.get("regular_discount_remarks"),
                ))

            for key_map, sm in SM_PRICE.items():
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="SM",
                    platform_item_code=sm.get("platform_item_code"),
                    platform_item_name=sm.get("platform_item_name"),
                    unit_price=sm.get("unit_price"),
                    regular_discount=sm.get("regular_discount"),
                    regular_discount_remarks=sm.get("regular_discount_remarks"),
                ))

            for key_map, ecom in SHOPEE_PRICE.items():
                parsed = parse_shopee_entry(key_map, ecom)
                mapping_arr.append(SupermarketMappingRows(
                    key_map=key_map,
                    market="ECOM",
                    platform_item_name=key_map,
                    unit_price=parsed.get("unit_price"),
                    special_price=parsed.get("special_price"),
                ))

            if not mapping_arr:
                return {"msg": "Nothing to insert"}

            db.add_all(mapping_arr)
            db.commit()

            return JSONResponse(
                content={"msg": "Created Successfully"}
            )
    except OperationalError as e:
        raise HTTPException(status_code=500, detail=f"Database is not reachable {e}")


@supermarket_rows.get("/supermarket-rows")
def get_supermarket_rows_api(market: Optional[str] = Query(''), db: Session = Depends(get_db)):
    try:
        if not market:
            rows = (db.query(SupermarketMappingRows)
                    .order_by(SupermarketMappingRows.updated_at.desc()).all())
        else:
            rows = (
                db.query(SupermarketMappingRows)
                .filter(SupermarketMappingRows.market == market.upper())
                .order_by(SupermarketMappingRows.updated_at.desc())
                .all()
            )
        return rows
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is not reachable")


@supermarket_rows.post("/supermarket-rows", response_model=SupermarketMappingRowsResponse, status_code=201)
async def create_row(data: SupermarketMappingRowsCreate, db: Session = Depends(get_db)):
    try:
        row = SupermarketMappingRows(
            market=data.market,
            key_map=data.key_map,
            sku_at_adre=data.sku_at_adre,
            platform_item_code=data.platform_item_code,
            platform_item_name=data.platform_item_name,
            unit_price=data.unit_price,
            special_price=data.special_price,
            regular_discount=data.regular_discount,
            regular_discount_remarks=data.regular_discount_remarks,
            regular_discount_2=data.regular_discount_2,
            regular_discount_remarks_2=data.regular_discount_remarks_2,
            special_discount=data.special_discount,
            is_active=data.is_active,
        )

        db.add(row)
        db.commit()
        db.refresh(row)

        return JSONResponse(
            status_code=201,
            content={"msg": "Created Successfully", "row": jsonable_encoder(row)}
        )
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except Exception as e:
        print("Message Error: ", e)
        raise HTTPException(status_code=500, detail="Something went wrong")


@supermarket_rows.put("/supermarket-rows/{row_id}")
async def update_row(row_id: str, data: SupermarketMappingRowsCreate, db: Session = Depends(get_db)):
    try:
        row = (
            db.query(SupermarketMappingRows)
            .filter(SupermarketMappingRows.id == row_id)
            .one_or_none()
        )

        if row is None:
            raise HTTPException(status_code=404, detail="Row not found")

        row.market = data.market
        row.key_map = data.key_map
        row.sku_at_adre = data.sku_at_adre
        row.platform_item_code = data.platform_item_code
        row.platform_item_name = data.platform_item_name
        row.unit_price = data.unit_price
        row.special_price = data.special_price
        row.regular_discount = data.regular_discount
        row.regular_discount_remarks = data.regular_discount_remarks
        row.regular_discount_2 = data.regular_discount_2
        row.regular_discount_remarks_2 = data.regular_discount_remarks_2
        row.special_discount = data.special_discount
        row.is_active = data.is_active

        db.commit()
        db.refresh(row)

        return JSONResponse(
            status_code=201,
            content={"msg": "Updated Successfully", "id": str(row.id)}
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


@supermarket_rows.delete("/supermarket-rows/{row_id}")
async def delete_row(row_id: str, db: Session = Depends(get_db)):
    try:
        row = (
            db.query(SupermarketMappingRows)
            .filter(SupermarketMappingRows.id == row_id)
            .one_or_none()
        )

        if row is None:
            raise HTTPException(status_code=404, detail="Row not found")

        db.delete(row)
        db.commit()

        return JSONResponse(status_code=200, content={"msg": "Deleted Successfully"})

    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print("Message Error:", e)
        raise HTTPException(status_code=500, detail="Something went wrong")