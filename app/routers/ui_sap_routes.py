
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


@ui_sap_router.get("/invoices/test", name="invoices_list_test2")
async def invoices_list_test(request: Request):
    return JSONResponse(content=sap_client.get_all_invoices())


@ui_sap_router.get("/invoices/{id}/test", name="invoice_detail_test")
async def invoice_detail_test(request: Request, id: int):
    return JSONResponse(content=sap_client.get_invoice_by_id(id))


@ui_sap_router.get("/picklists/{id}/test", name="picklist_detail_test")
async def picklist_detail_test(request: Request, id: int):
    return JSONResponse(content=sap_client.get_pick_list_by_id(id))


@ui_sap_router.get("/credit-memos/test", name="credit_memos_list_test")
async def credit_memos_list_test(request: Request):
    return JSONResponse(content=sap_client.get_all_credit_memos())


# ══════════════════════════════════════════════════════
# PICK & PACK — JSON API ENDPOINTS
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/api/orders/open", name="api_open_orders")
async def api_open_orders(
    page:      int = Query(1,  ge=1,  description="Page number (1-based)"),
    page_size: int = Query(50, ge=1, le=500, description="Lines per page"),
):
    """
    Open Sales Orders for Pick & Pack — paginated, excluding lines already
    covered by Released pick lists.
    """
    try:
        result = sap_client.get_open_orders(page=page, page_size=page_size)
        if result is None:
            return JSONResponse(
                {"orders": [], "total_lines": 0, "has_more": False,
                 "error": "SAP connection failed"},
                status_code=502,
            )
        result.setdefault("orders", [])
        result.setdefault("total_lines", 0)
        result.setdefault("has_more", False)
        return JSONResponse(result)
    except Exception as e:
        logger.exception("api_open_orders error: %s", e)
        return JSONResponse(
            {"orders": [], "total_lines": 0, "has_more": False, "error": str(e)},
            status_code=500,
        )


@ui_sap_router.get("/api/customers", name="api_customers")
async def api_customers():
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
    try:
        raw = sap_client.get_items()
        slim = [
            {
                "ItemCode":   it.get("ItemCode"),
                "ItemName":   it.get("ItemName") or it.get("ItemCode", ""),
                "OnHand":     round(float(it.get("OnHand") or it.get("QuantityOnStock") or 0), 2),
                "BuyUnitMsr": it.get("BuyUnitMsr") or "PCS",
                "DfltWH":     it.get("DfltWH") or it.get("DefaultWarehouse") or "",
            }
            for it in (raw or [])
            if it.get("ItemCode")
        ]
        return JSONResponse({"value": slim})
    except Exception as e:
        logger.exception("api_items error: %s", e)
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/items/{item_code}", name="api_item_detail")
async def api_item_detail(item_code: str):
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
    try:
        raw = sap_client.get_vat_groups() or []
        return JSONResponse({"value": raw})
    except Exception as e:
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/warehouses", name="api_warehouses")
async def api_warehouses():
    try:
        raw = sap_client.get_warehouses() or []
        return JSONResponse({"value": raw})
    except Exception as e:
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/price-lists", name="api_price_lists")
async def api_price_lists():
    try:
        raw = sap_client.get_price_lists() or []
        return JSONResponse({"value": raw})
    except Exception as e:
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/picklists/release", name="api_picklist_release")
async def api_picklists_release():
    """Released pick lists, each line enriched with CardCode, CardName, ItemCode, etc."""
    try:
        picklists = sap_client.get_picklists_release()
        return JSONResponse({"value": picklists or []})
    except Exception as e:
        logger.exception("api_picklists_release error: %s", e)
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)


@ui_sap_router.get("/api/picklists/picked", name="api_picklist_picked")
async def api_picklists_picked():
    try:
        picklists = sap_client.get_picklists_picked()
        return JSONResponse({"value": picklists or []})
    except Exception as e:
        logger.exception("api_picklists_picked error: %s", e)
        return JSONResponse({"error": str(e)}, status_code=500)


@ui_sap_router.post("/api/picklists", name="api_create_picklist")
async def api_create_picklist(request: Request):
    """
    Create a PickList in SAP then explicitly set Status=ps_Released.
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
        pick_id  = created.get("Absoluteentry") or created.get("AbsoluteEntry")
        if pick_id:
            pick_id = int(pick_id)
            created["Absoluteentry"] = pick_id
            sap_client.update_pick_list(pick_id, {"Status": "ps_Released"})

        sap_client.invalidate_cache()
        return JSONResponse(created, status_code=201)

    except Exception as e:
        logger.exception("api_create_picklist error: %s", e)
        return JSONResponse({"error": {"message": {"value": str(e)}}}, status_code=500)


@ui_sap_router.patch("/api/picklists/{pick_id}", name="api_update_picklist")
async def api_update_picklist(pick_id: int, request: Request):
    """
    PATCH a pick list.

    Modes:
    1. Plain update  →  { "Status": "ps_Released" }
    2. Mark Picked   →  { "Status": "ps_Picked", "lines": [{OrderRowID, PickedQuantity}, …] }
       "lines" is optional — omit to pick all at full ReleasedQuantity.

    SAP B1 SL -2007 root cause: sending read-only fields (OrderEntry,
    ReleasedQuantity) in PickListsLines during a PATCH causes an internal
    error.  Fix: send ONLY PickedQuantity (and optionally OrderRowID to
    identify the line) — nothing else.
    """
    try:
        body = await request.json()
        status_val = body.get("Status")

        # ── Case: mark as Picked ──────────────────────────────────────
        if status_val == "ps_Picked":
            frontend_lines = body.get("lines")  # optional [{OrderRowID, PickedQuantity}]

            # Fetch the live pick list so we know every line's ReleasedQuantity
            pl_resp = sap_client._get(f"PickLists({pick_id})")
            if not pl_resp or pl_resp.status_code != 200:
                err = getattr(pl_resp, "text", "Could not fetch pick list")
                logger.error("api_update_picklist: fetch PL %s failed: %s", pick_id, err[:200])
                return JSONResponse({"error": f"Could not fetch pick list {pick_id}"}, status_code=502)

            pl_data        = pl_resp.json()
            existing_lines = pl_data.get("PickListsLines", [])
            if not existing_lines:
                return JSONResponse({"error": "Pick list has no lines."}, status_code=400)

            # Build lookup: OrderRowID → PickedQuantity from frontend (partial pick)
            frontend_map: dict = {}
            if frontend_lines:
                for fl in frontend_lines:
                    rid = fl.get("OrderRowID")
                    qty = fl.get("PickedQuantity")
                    if rid is not None and qty is not None:
                        frontend_map[int(rid)] = float(qty)

            # ── CRITICAL: send ONLY PickedQuantity per line.
            # Do NOT include OrderEntry, ReleasedQuantity, or any other
            # read-only field — SAP throws -2007 if you do.
            patch_lines = []
            for ln in existing_lines:
                row_id   = ln.get("OrderRowID")
                released = float(ln.get("ReleasedQuantity") or 0)
                picked   = frontend_map.get(int(row_id), released) if row_id is not None else released
                patch_lines.append({
                    "OrderRowID":     row_id,
                    "PickedQuantity": picked,
                })

            patch_payload = {
                "Status":         "ps_Picked",
                "PickListsLines": patch_lines,
            }

            logger.info(
                "api_update_picklist: PATCH PL %s → ps_Picked, %d lines, payload=%s",
                pick_id, len(patch_lines), patch_payload
            )

            resp = sap_client._patch(f"PickLists({pick_id})", patch_payload)
            if resp is not None and resp.status_code == 204:
                sap_client.invalidate_cache()
                return JSONResponse({"status": "ok", "pick_id": pick_id, "lines_patched": len(patch_lines)})

            # Surface the real SAP error
            sap_err = "SAP PATCH failed"
            if resp is not None:
                try:
                    sap_err = resp.json().get("error", {}).get("message", {}).get("value", resp.text[:400])
                except Exception:
                    sap_err = resp.text[:400] if resp.text else sap_err
                logger.warning("api_update_picklist SAP error %s: %s", resp.status_code, sap_err)
            return JSONResponse({"error": sap_err}, status_code=400)

        # ── Case: any other PATCH ──────────────────────────────────────
        ok = sap_client.update_pick_list(pick_id, body)
        if ok:
            sap_client.invalidate_cache()
            return JSONResponse({"status": "ok"})
        return JSONResponse({"error": "SAP PATCH failed"}, status_code=400)

    except Exception as e:
        logger.exception("api_update_picklist error: %s", e)
        return JSONResponse({"error": str(e)}, status_code=500)


@ui_sap_router.post("/api/deliveries", name="api_create_delivery")
async def api_create_delivery(request: Request):
    """
    Post a Delivery Note to SAP B1.

    Expected payload:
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
    Supports partial delivery — just pass the subset of lines you want to deliver.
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

        logger.info("api_create_delivery → CardCode=%s Lines=%d", card_code, len(lines))

        resp = sap_client._post("DeliveryNotes", payload)

        if resp is not None and resp.status_code == 201:
            sap_client.invalidate_cache()
            return JSONResponse(resp.json(), status_code=201)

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

@ui_sap_router.post("/api/orders", name="api_create_order")
async def api_create_order(request: Request):
    try:
        payload = await request.json()

        card_code = (payload.get("CardCode") or "").strip()
        if not card_code:
            return JSONResponse({"error": "CardCode is required."}, status_code=400)

        lines = payload.get("DocumentLines") or []
        if not lines:
            return JSONResponse({"error": "DocumentLines cannot be empty."}, status_code=400)

        sp_raw = payload.get("SalesPersonCode")
        if sp_raw is not None and sp_raw != "":
            try:
                payload["SalesPersonCode"] = int(sp_raw)
            except (ValueError, TypeError):
                payload.pop("SalesPersonCode", None)
        else:
            payload.pop("SalesPersonCode", None)

        num_at_card = (payload.get("NumAtCard") or "").strip()
        if num_at_card:
            payload["NumAtCard"] = num_at_card
        else:
            payload.pop("NumAtCard", None)

        for field in ("CardName",):
            if not payload.get(field):
                payload.pop(field, None)

        logger.info("api_create_order → CardCode=%s Lines=%d", card_code, len(lines))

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
    from datetime import date as _date
    return templates.TemplateResponse(
        "create_sales_order.html",
        _ctx(request, today=_date.today().isoformat(), customers=[], items=[]),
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
    return templates.TemplateResponse(
        "sales_orders.html",
        _ctx(request, active_filter=filter),
    )


@ui_sap_router.get("/api/orders/list", name="api_orders_list")
async def api_orders_list(filter: str = "all"):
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
    doc     = sap_client.get_sales_order_by_id(id)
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
# Static paths MUST come before the dynamic /picklists/{id} route.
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
