
from fastapi import APIRouter, Request, Query
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse, RedirectResponse, Response
from datetime import date
import logging

from app.utils.sap_client import sap_client
from app.utils import date_format, currency_format

logger = logging.getLogger(__name__)

ui_sap_router = APIRouter()

# ── Change "src" to "templates" if that is your actual template folder ──
templates = Jinja2Templates(directory="src")
templates.env.filters["date_format"] = date_format.format_date
templates.env.filters["currency"]    = currency_format.currency_format


def _ctx(request: Request, **kwargs) -> dict:
    return {"request": request, **kwargs}


# ══════════════════════════════════════════════════════
# TEST / DEBUG ENDPOINTS
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/metadata/test", name="metadata_test")
async def metadata_test(request: Request):
    metadata = sap_client.get_metadata()
    if metadata:
        return Response(content=metadata, media_type="application/xml")
    return JSONResponse({"error": "Unable to fetch metadata"}, status_code=502)


@ui_sap_router.get("/markets/test", name="market_test")
async def get_markets_test(request: Request):
    return JSONResponse(content=sap_client.get_markets())


@ui_sap_router.get("/bp/all/test", name="bp_all_test")
async def get_bp_all_test(request: Request):
    return JSONResponse(content=sap_client.get_business_partners())


@ui_sap_router.get("/bp/test", name="bp_test")
async def get_bp_test(request: Request):
    return JSONResponse(content=sap_client.get_business_partners())


@ui_sap_router.get("/sp/{id}/test", name="sp_test")
async def get_sp_test(request: Request, id: int = 2):
    return JSONResponse(content=sap_client.sales_employee_by_id(id))


@ui_sap_router.get("/orders/create/test", name="create_order_test")
async def create_sales_order_test(request: Request):
    payload = {
        "Series": 8,
        "CardCode": "C19-00079",
        "CardName": "UNIACE MART",
        "DocDate": "2026-03-13",
        "DocDueDate": "2026-03-13",
        "Comments": "TEST",
        "DocumentLines": [
            {
                "ItemCode": "AGR",
                "Dscription": "ARAWAN Glutinous Rice 500 G X 20",
                "Quantity": 2,
                "PriceList": "",
                "U_d_rmrk_2": "SAMPLE",
            }
        ],
    }
    result = sap_client.create_sales_order(payload=payload)
    return JSONResponse(content=result)


@ui_sap_router.get("/orders/{id}/test", name="orders_detail_test")
async def sales_order_detail_test(request: Request, id: int):
    return JSONResponse(content=sap_client.get_sales_order_by_id(id))


@ui_sap_router.get("/invoices/first/test", name="invoice_first_test")
async def invoice_first_test(request: Request):
    return JSONResponse(content=sap_client.get_first_invoice())


@ui_sap_router.get("/invoices/last/test", name="invoice_last_test")
async def invoice_last_test(request: Request):
    return JSONResponse(content=sap_client.get_last_invoice())


@ui_sap_router.get("/invoices/{id}/next/test", name="invoice_next_test")
async def invoice_next_test(request: Request, id: int):
    return JSONResponse(content=sap_client.get_adjacent_invoices(id, direction="next"))


@ui_sap_router.get("/invoices/{id}/prev/test", name="invoice_prev_test")
async def invoice_prev_test(request: Request, id: int):
    return JSONResponse(content=sap_client.get_adjacent_invoices(id, direction="prev"))


# FIX-5: was "invoices_list_test" which clashed with "invoice_detail_test" at /invoices/{id}/test
# Both existed with the route name "invoices_list_test"; FastAPI raises duplicate name error on startup.
# Renamed to avoid the crash.
@ui_sap_router.get("/invoices/test", name="invoices_list_test2")
async def invoices_list_test(request: Request):
    return JSONResponse(content=sap_client.get_all_invoices())


@ui_sap_router.get("/invoices/{id}/test", name="invoice_detail_test")
async def invoice_detail_test(request: Request, id: int):
    return JSONResponse(content=sap_client.get_invoice_by_id(id))


# FIX-4: Moved /picklists/{id}/test ABOVE the catch-all /picklists/{id} — already was correct
# but kept here for clarity.
@ui_sap_router.get("/picklists/{id}/test", name="picklist_detail_test")
async def picklist_detail_test(request: Request, id: int):
    return JSONResponse(content=sap_client.get_pick_list_by_id(id))


@ui_sap_router.get("/credit-memos/test", name="credit_memos_list_test")
async def credit_memos_list_test(request: Request):
    return JSONResponse(content=sap_client.get_all_credit_memos())


# ══════════════════════════════════════════════════════
# PICK & PACK — JSON API ENDPOINTS
# Called by pick_and_pack.html JavaScript
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/api/orders/open", name="api_open_orders")
async def api_open_orders(
    page:      int = Query(1,  ge=1,  description="Page number (1-based)"),
    page_size: int = Query(50, ge=1, le=500, description="Lines per page"),
):
    """
    Open Sales Orders for Pick & Pack — paginated, excluding lines already
    covered by Released pick lists.
    Returns: { orders, page, page_size, total_lines, has_more }
    """
    result = sap_client.get_open_orders(page=page, page_size=page_size)
    if result is None:
        return JSONResponse({"orders": [], "error": "SAP connection failed"}, status_code=502)
    return JSONResponse(result)


@ui_sap_router.get("/api/customers", name="api_customers")
async def api_customers():
    """
    All Business Partners for the Customer filter modal.
    Returns slim payload: CardCode + CardName only (fast to render in the browser).
    """
    try:
        raw = sap_client.get_business_partners()
        slim = [
            {
                "CardCode":          bp.get("CardCode"),
                "CardName":          bp.get("CardName"),
                "Address":           bp.get("Address") or "",
                "LicTradNum":        bp.get("FederalTaxID") or bp.get("LicTradNum") or "",
                "Phone1":            bp.get("Phone1") or "",
                "Balance":           bp.get("CurrentAccountBalance") or 0,
                "SalesPersonCode":   bp.get("SalesPersonCode") or "",
                "SalesPersonName":   (bp.get("salesEmployeeDetails") or {}).get("SalesEmployeeName") or "",
            }
            for bp in (raw or [])
        ]
        return JSONResponse({"value": slim})
    except Exception as e:
        logger.exception("api_customers error: %s", e)
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/items", name="api_items")
async def api_items():
    """
    All active Items for the Items filter modal.
    Only returns ItemCode + ItemName to keep the payload small.
    """
    try:
        raw = sap_client.get_items()
        slim = [
            {"ItemCode": it.get("ItemCode"), "ItemName": it.get("ItemName") or it.get("ItemCode", "")}
            for it in (raw or [])
            if it.get("ItemCode")
        ]
        return JSONResponse({"value": slim})
    except Exception as e:
        logger.exception("api_items error: %s", e)
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)

# ──────────────────────────────────────────────────────────────────
# CREATE SO — Supporting API endpoints
# These feed the enhanced item lines in create_sales_order.html
# ──────────────────────────────────────────────────────────────────

@ui_sap_router.get("/api/items/{item_code}", name="api_item_detail")
async def api_item_detail(item_code: str):
    """
    Full item details for the Create SO line row.
    Returns VATGroupCode, DefaultWarehouse, SalesUnit, SalesPrice,
    PriceList (default list number), and ItemPrices[].
    Called by create_sales_order.js on ItemCode blur.
    """
    try:
        item = sap_client.get_item_by_code(item_code)
        if not item:
            return JSONResponse({"error": f"Item {item_code} not found"}, status_code=404)

        prices = []
        for p in (item.get("ItemPrices") or []):
            prices.append({
                "PriceList": p.get("PriceList"),
                "Price":     float(p.get("Price") or 0),
                "Currency":  p.get("Currency", ""),
            })

        return JSONResponse({
            "ItemCode":         item.get("ItemCode"),
            "ItemName":         item.get("ItemName"),
            "VATGroupCode":     item.get("VATGroupCode") or item.get("VatGroupCode") or "",
            "DefaultWarehouse": item.get("DefaultWarehouse") or item.get("DfltWH") or "",
            "SalesUnit":        item.get("SalesUnit") or item.get("BuyUnitMsr") or "PCS",
            "SalesPrice":       float(item.get("SalesPrice") or 0),
            "PriceList":        item.get("PriceList") or 1,
            "ItemPrices":       prices,
        })
    except Exception as e:
        logger.exception("api_item_detail error: %s", e)
        return JSONResponse({"error": str(e)}, status_code=500)


@ui_sap_router.get("/api/vat-groups", name="api_vat_groups")
async def api_vat_groups():
    """
    All VAT/Tax groups for the Tax Code dropdown on SO lines.
    Returns: [ { Code, Name, Rate } ]
    """
    try:
        raw = sap_client.get_tax_codes()
        groups = [
            {
                "Code": g.get("Code", ""),
                "Name": g.get("Name", ""),
                "Rate": float(g.get("Rate") or 0),
            }
            for g in (raw or [])
        ]
        return JSONResponse({"value": groups})
    except Exception as e:
        logger.exception("api_vat_groups error: %s", e)
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/warehouses", name="api_warehouses")
async def api_warehouses():
    """
    All warehouses for the Warehouse picker modal on SO lines.
    Returns: [ { WarehouseCode, WarehouseName } ]
    """
    try:
        raw = sap_client.get_warehouses()
        whs = [
            {
                "WarehouseCode": w.get("WarehouseCode", ""),
                "WarehouseName": w.get("WarehouseName", ""),
            }
            for w in (raw or [])
        ]
        return JSONResponse({"value": whs})
    except Exception as e:
        logger.exception("api_warehouses error: %s", e)
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/price-lists", name="api_price_lists")
async def api_price_lists():
    """
    All Price Lists from SAP — populates the Price List dropdown on SO lines.
    Returns: [ { PriceListNo, PriceListName } ]
    """
    try:
        raw = sap_client._fetch_all("PriceLists", select="PriceListNo,PriceListName", top=50)
        lists = [
            {
                "PriceListNo":   p.get("PriceListNo"),
                "PriceListName": p.get("PriceListName", ""),
            }
            for p in (raw or [])
        ]
        return JSONResponse({"value": lists})
    except Exception as e:
        logger.exception("api_price_lists error: %s", e)
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)



@ui_sap_router.get("/api/picklists/release", name="api_picklist_release")
async def api_picklists_release():
    """Released pick lists, each line enriched with CardCode, CardName, ItemCode, etc."""
    picklists = sap_client.get_picklists_release()
    return JSONResponse({"value": picklists or []})


@ui_sap_router.post("/api/picklists", name="api_create_picklist")
async def api_create_picklist(request: Request):
    """
    Create a PickList in SAP then explicitly set Status=ps_Released.
    SAP usually auto-releases on creation but we patch to be safe.
    """
    sap_client.ensure_authenticated()
    try:
        payload = await request.json()
        resp = sap_client._post("PickLists", payload)

        if resp is None or resp.status_code != 201:
            err_text = getattr(resp, "text", "No response from SAP")
            status   = getattr(resp, "status_code", 502)
            logger.warning("api_create_picklist SAP error %s: %s", status, err_text[:300])
            return JSONResponse(
                {"error": {"message": {"value": err_text}}},
                status_code=status,
            )

        created  = resp.json()
        pick_id  = created.get("Absoluteentry")
        if pick_id:
            sap_client.update_pick_list(pick_id, {"Status": "ps_Released"})

        return JSONResponse(created, status_code=201)

    except Exception as e:
        logger.exception("api_create_picklist error: %s", e)
        return JSONResponse({"error": {"message": {"value": str(e)}}}, status_code=500)


@ui_sap_router.patch("/api/picklists/{pick_id}", name="api_update_picklist")
async def api_update_picklist(pick_id: int, request: Request):
    """PATCH a pick list — update PickedQuantity on lines and/or Status."""
    try:
        payload = await request.json()
        ok = sap_client.update_pick_list(pick_id, payload)
        if ok:
            return JSONResponse({"status": "ok"})
        return JSONResponse({"error": "SAP PATCH failed"}, status_code=400)
    except Exception as e:
        logger.exception("api_update_picklist error: %s", e)
        return JSONResponse({"error": str(e)}, status_code=500)


@ui_sap_router.post("/api/deliveries", name="api_create_delivery")
async def api_create_delivery(request: Request):
    """
    Post a Delivery Note to SAP B1.

    Expected payload from the frontend:
    {
      "CardCode":   "C19-00079",
      "DocDate":    "2026-03-22",
      "DocDueDate": "2026-03-22",
      "Comments":   "...",
      "DocumentLines": [
        {
          "BaseType":     17,
          "BaseEntry":    <SO DocEntry>,
          "BaseLine":     <SO LineNum>,
          "Quantity":     <qty>,
          "WarehouseCode": "WH01"
        }
      ]
    }
    """
    try:
        payload = await request.json()

        card_code = (payload.get("CardCode") or "").strip()
        if not card_code:
            logger.error("api_create_delivery called with empty CardCode. Payload: %s", payload)
            return JSONResponse(
                {"error": "CardCode is missing. Cannot create delivery without a customer."},
                status_code=400,
            )

        lines = payload.get("DocumentLines", [])
        if not lines:
            return JSONResponse({"error": "No DocumentLines in delivery payload."}, status_code=400)

        logger.info(
            "api_create_delivery → CardCode=%s Lines=%d",
            card_code, len(lines)
        )

        # FIX-3: Call _post directly so we can surface the real SAP error body.
        # Previously create_delivery() returned None on failure, losing the SAP error message.
        resp = sap_client._post("DeliveryNotes", payload)

        if resp is not None and resp.status_code == 201:
            return JSONResponse(resp.json(), status_code=201)

        # Pull the real SAP error from the response body
        sap_error = "SAP rejected the delivery."
        if resp is not None:
            try:
                sap_error = resp.json().get("error", {}).get("message", {}).get("value", resp.text[:500])
            except Exception:
                sap_error = resp.text[:500] if resp.text else sap_error
            logger.warning("api_create_delivery SAP error %s: %s", resp.status_code, sap_error)

        return JSONResponse({"error": sap_error}, status_code=400)

    except Exception as e:
        logger.exception("api_create_delivery error: %s", e)
        return JSONResponse({"error": str(e)}, status_code=500)


# ══════════════════════════════════════════════════════
# SALES ORDERS — UI Pages + API
# ══════════════════════════════════════════════════════

# FIX-1: POST /api/orders was missing entirely.
# create_sales_order.js submits here (fetch('/api/orders', {method:'POST',...}))
# but no route existed — every SO creation silently failed with a 404/405.
@ui_sap_router.post("/api/orders", name="api_create_order")
async def api_create_order(request: Request):
    """
    Create a Sales Order in SAP B1.

    Expected JSON payload mirrors the SAP Orders entity:
    {
      "CardCode":        "C19-00079",
      "CardName":        "UNIACE MART",
      "DocDate":         "2026-03-23",
      "DocDueDate":      "2026-03-23",
      "NumAtCard":       "PO-2026-001",   ← customer reference / PO number
      "Comments":        "...",
      "SalesPersonCode": 5,          ← must be integer
      "DocumentLines": [
        {
          "ItemCode":        "AGR",
          "ItemDescription": "...",
          "Quantity":        2,
          "UnitPrice":       100.00,
          "WarehouseCode":   "WH01",
          "UomCode":         "PCS"
        }
      ]
    }
    """
    try:
        payload = await request.json()

        # Guard: CardCode required
        card_code = (payload.get("CardCode") or "").strip()
        if not card_code:
            return JSONResponse({"error": "CardCode is required."}, status_code=400)

        # Guard: at least one line
        lines = payload.get("DocumentLines") or []
        if not lines:
            return JSONResponse({"error": "DocumentLines cannot be empty."}, status_code=400)

        # FIX-2: SalesPersonCode must be int — the JS form sends it as a string,
        # which SAP rejects with a type-mismatch error.
        sp_raw = payload.get("SalesPersonCode")
        if sp_raw is not None and sp_raw != "":
            try:
                payload["SalesPersonCode"] = int(sp_raw)
            except (ValueError, TypeError):
                payload.pop("SalesPersonCode", None)
        else:
            payload.pop("SalesPersonCode", None)

        # NumAtCard — customer reference / PO number (optional but pass it if provided)
        num_at_card = (payload.get("NumAtCard") or "").strip()
        if num_at_card:
            payload["NumAtCard"] = num_at_card
        else:
            payload.pop("NumAtCard", None)   # don't send empty string to SAP

        # Remove empty/None fields SAP won't accept
        for field in ("CardName",):
            if not payload.get(field):
                payload.pop(field, None)

        logger.info("api_create_order → CardCode=%s Lines=%d", card_code, len(lines))

        # Use _post directly to surface the full SAP error on failure
        resp = sap_client._post("Orders", payload)

        if resp is not None and resp.status_code == 201:
            return JSONResponse(resp.json(), status_code=201)

        sap_error = "SAP rejected the order."
        if resp is not None:
            try:
                sap_error = resp.json().get("error", {}).get("message", {}).get("value", resp.text[:500])
            except Exception:
                sap_error = resp.text[:500] if resp.text else sap_error
            logger.warning("api_create_order SAP error %s: %s", resp.status_code, sap_error)

        return JSONResponse({"error": sap_error}, status_code=400)

    except Exception as e:
        logger.exception("api_create_order error: %s", e)
        return JSONResponse({"error": str(e)}, status_code=500)


@ui_sap_router.get("/orders/create", name="create_order_detail")
async def create_sales_order_detail(request: Request):
    # Data is loaded lazily via /api/customers and /api/items JS calls.
    # Do NOT fetch customers/items here — it blocks the page for 5-10s.
    return templates.TemplateResponse(
        "create_sales_order.html",
        _ctx(request),
    )


@ui_sap_router.get("/orders/update", name="update_order_detail")
async def update_sales_order_detail(request: Request):
    return templates.TemplateResponse("update_sales_order.html", _ctx(request))


@ui_sap_router.get("/orders/open", name="order_detail_open")
async def open_orders_page(request: Request):
    data = sap_client.get_open_orders()
    return templates.TemplateResponse(
        "open_orders_to_be_release.html",
        _ctx(request, data=data),
    )


@ui_sap_router.get("/orders", name="orders_list")
async def sales_orders_list(request: Request, filter: str = "all"):
    """
    Page shell only — data is loaded async via /api/orders/list.
    This makes the page appear instantly; the table populates in the background.
    """
    return templates.TemplateResponse(
        "sales_orders.html",
        _ctx(request, active_filter=filter),
    )


@ui_sap_router.get("/api/orders/list", name="api_orders_list")
async def api_orders_list(filter: str = "all"):
    """
    JSON endpoint for the sales orders table.
    Called by the browser after the page shell renders.
    """
    try:
        if filter == "open":
            data = sap_client.get_open_orders_no_picklist()
        else:
            data = sap_client.get_all_sales_orders()
        return JSONResponse({"orders": data or [], "filter": filter})
    except Exception as e:
        logger.exception("api_orders_list error: %s", e)
        return JSONResponse({"orders": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/orders/first", name="order_first")
async def sales_order_first(request: Request):
    doc       = sap_client.get_first_sales_order()
    doc_entry = doc.get("DocEntry") if doc else None
    next_pl   = sap_client.get_adjacent_pick_list(doc_entry, "next") if doc_entry else None
    prev_pl   = sap_client.get_adjacent_pick_list(doc_entry, "prev") if doc_entry else None
    return templates.TemplateResponse(
        "sales_order.html",
        _ctx(request, sales_order=doc, next_picklist=next_pl, prev_picklist=prev_pl),
    )


@ui_sap_router.get("/orders/last", name="order_last")
async def sales_order_last(request: Request):
    doc       = sap_client.get_last_sales_order()
    doc_entry = doc.get("DocEntry") if doc else None
    next_pl   = sap_client.get_adjacent_pick_list(doc_entry, "next") if doc_entry else None
    prev_pl   = sap_client.get_adjacent_pick_list(doc_entry, "prev") if doc_entry else None
    return templates.TemplateResponse(
        "sales_order.html",
        _ctx(request, sales_order=doc, next_picklist=next_pl, prev_picklist=prev_pl),
    )


@ui_sap_router.get("/orders/{id}/next", name="order_next")
async def sales_order_next(request: Request, id: int):
    doc = sap_client.get_adjacent_sales_order(id, direction="next")
    if not doc:
        return RedirectResponse(f"/orders/{id}")
    next_pl = sap_client.get_adjacent_pick_list(id, "next")
    prev_pl = sap_client.get_adjacent_pick_list(id, "prev")
    return templates.TemplateResponse(
        "sales_order.html",
        _ctx(request, sales_order=doc, next_picklist=next_pl, prev_picklist=prev_pl),
    )


@ui_sap_router.get("/orders/{id}/prev", name="order_prev")
async def sales_order_prev(request: Request, id: int):
    doc = sap_client.get_adjacent_sales_order(id, direction="prev")
    if not doc:
        return RedirectResponse(f"/orders/{id}")
    next_pl = sap_client.get_adjacent_pick_list(id, "next")
    prev_pl = sap_client.get_adjacent_pick_list(id, "prev")
    return templates.TemplateResponse(
        "sales_order.html",
        _ctx(request, sales_order=doc, next_picklist=next_pl, prev_picklist=prev_pl),
    )


@ui_sap_router.get("/orders/{id}", name="order_detail")
async def sales_order_detail(request: Request, id: int):
    doc     = sap_client.get_sales_order_by_id(id)  # SalesPersonName resolved inside
    next_pl = sap_client.get_adjacent_pick_list(id, "next")
    prev_pl = sap_client.get_adjacent_pick_list(id, "prev")
    return templates.TemplateResponse(
        "sales_order.html",
        _ctx(request, sales_order=doc, next_picklist=next_pl, prev_picklist=prev_pl),
    )


# ══════════════════════════════════════════════════════
# PICK & PACK — UI Page
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/pick-and-pack", name="pick_and_pack")
async def pick_and_pack(request: Request):
    return templates.TemplateResponse(
        "pick_and_pack.html",
        {"request": request, "today": date.today().isoformat()},
    )


# ══════════════════════════════════════════════════════
# PICK LISTS — UI Pages
# FIX-4: Static paths (/picklists/test, /picklists/first, /picklists/last) MUST come
# before the dynamic /picklists/{id} route, otherwise FastAPI routes "first"/"last"/"test"
# as an integer id and raises a 422 Unprocessable Entity.
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/picklists/test", name="picklists_list_test")
async def picklists_list_test(request: Request):
    return JSONResponse(content=sap_client.get_all_pick_lists())


@ui_sap_router.get("/picklists/first", name="picklists_first")
async def picklist_first(request: Request):
    doc = sap_client.get_first_pick_list()
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=doc))


@ui_sap_router.get("/picklists/last", name="picklists_last")
async def picklist_last(request: Request):
    doc = sap_client.get_last_pick_list()
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=doc))


@ui_sap_router.get("/picklists", name="picklists_list")
async def picklists_list(request: Request):
    data = sap_client.get_all_pick_lists()
    return templates.TemplateResponse("picklists.html", _ctx(request, all_picklists=data))


@ui_sap_router.get("/picklists/{id}/next", name="picklist_next")
async def picklist_next(request: Request, id: int):
    picklist = sap_client.get_adjacent_pick_list(id, direction="next")
    if not picklist:
        return RedirectResponse(f"/picklists/{id}")
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=picklist))


@ui_sap_router.get("/picklists/{id}/prev", name="picklist_prev")
async def picklist_prev(request: Request, id: int):
    picklist = sap_client.get_adjacent_pick_list(id, direction="prev")
    if not picklist:
        return RedirectResponse(f"/picklists/{id}")
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=picklist))


@ui_sap_router.get("/picklists/{id}", name="picklist_detail")
async def picklist_detail(request: Request, id: int):
    doc = sap_client.get_pick_list_by_id(id)
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=doc))


# ══════════════════════════════════════════════════════
# DELIVERIES — UI Pages
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/deliveries/market/search", name="deliveries_market_search")
async def deliveries_market_search(request: Request):
    return templates.TemplateResponse("delivery_market_search.html", _ctx(request))


@ui_sap_router.get("/deliveries/market", name="deliveries_market")
async def deliveries_market(request: Request):
    return templates.TemplateResponse("delivery_market.html", _ctx(request))


@ui_sap_router.get("/deliveries/first", name="delivery_first")
async def delivery_first(request: Request):
    doc = sap_client.get_first_delivery()
    return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))


@ui_sap_router.get("/deliveries/last", name="delivery_last")
async def delivery_last(request: Request):
    doc = sap_client.get_last_delivery()
    return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))


@ui_sap_router.get("/deliveries", name="deliveries_list")
async def deliveries_list(request: Request):
    data = sap_client.get_deliveries()
    return templates.TemplateResponse("deliveries.html", _ctx(request, all_deliveries=data))


@ui_sap_router.get("/deliveries/{id}/next", name="delivery_next")
async def delivery_next(request: Request, id: int):
    doc = sap_client.get_adjacent_delivery(id, direction="next")
    if not doc:
        return RedirectResponse(f"/deliveries/{id}")
    return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))


@ui_sap_router.get("/deliveries/{id}/prev", name="delivery_prev")
async def delivery_prev(request: Request, id: int):
    doc = sap_client.get_adjacent_delivery(id, direction="prev")
    if not doc:
        return RedirectResponse(f"/deliveries/{id}")
    return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))


@ui_sap_router.get("/deliveries/{id}", name="delivery_detail")
async def delivery_detail(request: Request, id: int):
    doc = sap_client.get_delivery_by_id(id)
    return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))


# ══════════════════════════════════════════════════════
# A/R INVOICES — UI Pages
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/invoices/first", name="invoice_first")
async def invoice_first(request: Request):
    doc = sap_client.get_first_invoice()
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))


@ui_sap_router.get("/invoices/last", name="invoice_last")
async def invoice_last(request: Request):
    doc = sap_client.get_last_invoice()
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))


@ui_sap_router.get("/invoices", name="invoices_list")
async def invoices_list(request: Request):
    data = sap_client.get_all_invoices()
    return templates.TemplateResponse("invoices.html", _ctx(request, all_invoices=data))


@ui_sap_router.get("/invoices/{id}/next", name="invoice_next")
async def invoice_next(request: Request, id: int):
    doc = sap_client.get_adjacent_invoices(id, direction="next")
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))


@ui_sap_router.get("/invoices/{id}/prev", name="invoice_prev")
async def invoice_prev(request: Request, id: int):
    doc = sap_client.get_adjacent_invoices(id, direction="prev")
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))


@ui_sap_router.get("/invoices/{id}", name="invoice_detail")
async def invoice_detail(request: Request, id: int):
    doc = sap_client.get_invoice_by_id(id)
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))


# ══════════════════════════════════════════════════════
# CREDIT MEMOS — UI Pages
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/credit-memos", name="credit_memos_list")
async def credit_memos_list(request: Request, from_invoice: int = None):
    data = sap_client.get_all_credit_memos()
    return templates.TemplateResponse(
        "credit_memos.html",
        _ctx(request, all_credit_memos=data, from_invoice=from_invoice),
    )


@ui_sap_router.get("/credit-memos/{id}", name="credit_memo_detail")
async def credit_memo_detail(request: Request, id: int):
    doc = sap_client.get_credit_memo_by_id(id)
    return templates.TemplateResponse("credit_memo.html", _ctx(request, credit_memo=doc))


# ══════════════════════════════════════════════════════
# DEBIT MEMOS — UI Pages
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/debit-memos", name="debit_memos_list")
async def debit_memos_list(request: Request):
    data = sap_client.get_all_debit_memos()
    return templates.TemplateResponse("debit_memos.html", _ctx(request, all_debit_memos=data))


@ui_sap_router.get("/debit-memos/{id}", name="debit_memo_detail")
async def debit_memo_detail(request: Request, id: int):
    doc = sap_client.get_debit_memo_by_id(id)
    return templates.TemplateResponse("debit_memo.html", _ctx(request, debit_memo=doc))