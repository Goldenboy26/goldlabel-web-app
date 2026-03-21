"""
SAP B1 UI Routes — Full Document Chain
Sales Order → Pick List → Delivery → A/R Invoice → Credit Memo / Debit Memo
"""
from fastapi import APIRouter, Request, Query
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse, RedirectResponse, Response
from datetime import date

from app.utils.sap_client import sap_client
from app.utils import date_format, currency_format


ui_sap_router = APIRouter()
templates = Jinja2Templates(directory="src")

templates.env.filters["date_format"] = date_format.format_date
templates.env.filters["currency"] = currency_format.currency_format
import logging

logger = logging.getLogger(__name__)

def _ctx(request: Request, **kwargs) -> dict:
    return {"request": request, **kwargs}

# ══════════════════════════════════════════════════════
# SALES ORDERS
# ══════════════════════════════════════════════════════

#test
@ui_sap_router.get("/metadata/test", name="metadata_test")
async def sap_data(request: Request):
    metadata = sap_client.get_metadata()

    if metadata:
        return Response(content=metadata, media_type="application/xml")

    return {"error": "Unable to fetch metadata"}

#test
@ui_sap_router.get("/markets/test", name="market__test")
async def get_markets(request: Request):
    markets = sap_client.get_markets()

    return JSONResponse(content=markets)

@ui_sap_router.get("/bp/all/test", name="bp_all_test")
async def get_bp_detail(request: Request):
    customers = sap_client.get_business_partners()
    return JSONResponse(content=customers)

@ui_sap_router.get("/bp/test", name="bp_test")
async def get_bp_detail(request: Request):
    customers = sap_client.get_business_partners()
    return JSONResponse(content=customers)

@ui_sap_router.get("/sp/{id}/test", name="sp_test")
async def get_sp_detail(request: Request, id: int = 2):
    customers = sap_client.sales_employee_by_id(id)
    return JSONResponse(content=customers)

@ui_sap_router.get("/orders/create/test", name="create_order_detail_test")
async def create_sales_order_detail_test(
        request: Request
    ):

    payload = {
        "Series": 8,
        "CardCode": 'C19-00079',
        "CardName": 'UNIACE MART',
        "CntctCode": '',
        "NumAtCard": '',
        "DocNum": '',
        "DocDate": '2026-03-13',
        "DocDueDate": '2026-03-13',
        "TaxDate": '',
        "GroupNum": '',
        "Comments": 'TEST',
        # "DiscPrct": '',
        # "DiscSum": '',
        # "VatSum": '',
        # "DocTotal": '',
        "DocumentLines": [
            {
                "ItemCode": 'AGR',
                "Dscription": 'ARAWAN Glutinous Rice 500 G X 20',
                "Quantity": 2,
                # "UseBaseUn": '',
                # "UomCodeDisplay": '',
                # 'PromoCode': '',
                'PriceList': '',
                # 'VatGroup': '',
                # 'WhsCode': '',
                # 'Price': '',
                # 'OverridePrice': '',
                # 'LineTotal': '',
                # 'GTotal': '',
                # 'FreeTxt': '',
                'U_d_rmrk_2': 'SAMPLE',
            }
        ]
    }

    customers = sap_client.create_sales_order(payload=payload)
    return JSONResponse(content=customers)

@ui_sap_router.get("/orders/create", name="create_order_detail")
async def create_sales_order_detail(request: Request):
    customers = sap_client.get_business_partners()
    return templates.TemplateResponse("create_sales_order.html", _ctx(request, customers=customers))

@ui_sap_router.get("/orders/update", name="update_order_detail")
async def update_sales_order_detail(request: Request):
    return templates.TemplateResponse("update_sales_order.html", {"request": request})

@ui_sap_router.get("/orders/open", name="order_detail_open")
async def open_orders(request: Request):
    data = sap_client.get_open_orders()
    return templates.TemplateResponse("open_orders_to_be_release.html", _ctx(request, data=data))

#test
@ui_sap_router.get("/orders/{id}/test", name="orders_list_test")
async def sales_orders_list(request: Request, id: int = 0):
    data = sap_client.get_sales_order_by_id(id)
    return JSONResponse(content=data)

@ui_sap_router.get("/orders", name="orders_list")
async def sales_orders_list(request: Request):
    data = sap_client.get_all_sales_orders()
    return templates.TemplateResponse("sales_orders.html", _ctx(request, all_sales_orders=data))


@ui_sap_router.get("/orders/first", name="order_first")
async def sales_order_first(request: Request):
    doc = sap_client.get_first_sales_order()
    next_picklist = sap_client.get_adjacent_pick_list(id, "next")
    prev_picklist = sap_client.get_adjacent_pick_list(id, "prev")
    return templates.TemplateResponse("sales_order.html", _ctx(request, sales_order=doc, next_picklist=next_picklist, prev_picklist=prev_picklist))


@ui_sap_router.get("/orders/last", name="order_last")
async def sales_order_last(request: Request):
    doc = sap_client.get_last_sales_order()
    next_picklist = sap_client.get_adjacent_pick_list(id, "next")
    prev_picklist = sap_client.get_adjacent_pick_list(id, "prev")
    return templates.TemplateResponse("sales_order.html", _ctx(request, sales_order=doc, next_picklist=next_picklist, prev_picklist=prev_picklist))

@ui_sap_router.get("/orders/{id}/next", name="order_next")
async def sales_order_next(request: Request, id: int):
    doc = sap_client.get_adjacent_sales_order(id, direction="next")
    next_picklist = sap_client.get_adjacent_pick_list(id, "next")
    prev_picklist = sap_client.get_adjacent_pick_list(id, "prev")
    if not doc:
        return RedirectResponse(f"/orders/{id}")

    return templates.TemplateResponse("sales_order.html", _ctx(request, sales_order=doc,next_picklist=next_picklist, prev_picklist=prev_picklist))

@ui_sap_router.get("/orders/{id}/prev", name="order_prev")
async def sales_order_prev(request: Request, id: int):
    doc = sap_client.get_adjacent_sales_order(id, direction="prev")
    next_picklist = sap_client.get_adjacent_pick_list(id, "next")
    prev_picklist = sap_client.get_adjacent_pick_list(id, "prev")
    if not doc:
        return RedirectResponse(f"/orders/{id}")

    return templates.TemplateResponse("sales_order.html", _ctx(request, sales_order=doc, next_picklist=next_picklist, prev_picklist=prev_picklist))

@ui_sap_router.get("/orders/{id}", name="order_detail")
async def sales_order_detail(request: Request, id: int):
    doc = sap_client.get_sales_order_by_id(id)
    next_picklist = sap_client.get_adjacent_pick_list(id, "next")
    prev_picklist = sap_client.get_adjacent_pick_list(id, "prev")
    return templates.TemplateResponse("sales_order.html", _ctx(request, sales_order=doc, next_picklist=next_picklist, prev_picklist=prev_picklist))

# ══════════════════════════════════════════════════════
# PICK LISTS
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/pick-and-pack", name="pick_and_pack")
async def pick_and_pack(request: Request):
    return templates.TemplateResponse("pick_and_pack.html", {
        "request": request,
        "today":   date.today().isoformat(),
    })

@ui_sap_router.get("/api/orders/open")
async def api_open_orders():
    if not sap_client.is_authenticated:
        sap_client.ensure_session()

    try:
        url = (
            f"{sap_client.base_url}/Orders"
            f"?$filter=DocumentStatus eq 'bost_Open'"
            f"&$select=DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocumentLines"
            f"&$top=500"
            f"&$orderby=DocEntry desc"
        )
        resp = sap_client.session.get(url, verify=False, timeout=30)
        if resp.status_code == 200:
            return JSONResponse(resp.json())
        return JSONResponse({"value": [], "error": f"SAP {resp.status_code}"}, status_code=resp.status_code)
    except Exception as e:
        return JSONResponse({"value": [], "error": str(e)}, status_code=500)

@ui_sap_router.get("/api/picklists/release", name="picklist_release")
async def api_picklists_release(request: Request):
    picklists_released = sap_client.get_picklists_release()
    return JSONResponse({"value": picklists_released, "error": ""})

@ui_sap_router.post("/api/picklists")
async def api_create_picklist(request: Request):
    if not sap_client.is_authenticated:
        sap_client.login()

    try:
        payload = await request.json()

        resp = sap_client.session.post(
            f"{sap_client.base_url}/PickLists",
            json=payload,
            verify=False,
            timeout=30
        )
        if resp.status_code != 201:
            return JSONResponse(
                {"error": {"message": {"value": resp.text}}},
                status_code=resp.status_code
            )

        created = resp.json()
        pick_id  = created.get("Absoluteentry")

        if pick_id:
            sap_client.session.patch(
                f"{sap_client.base_url}/PickLists({pick_id})",
                json={"Status": "plsReleased"},
                verify=False,
                timeout=30
            )

        if not sap_client.is_authenticated:
            sap_client.login()


        return JSONResponse(created, status_code=201)

    except Exception as e:
        return JSONResponse({"error": {"message": {"value": str(e)}}}, status_code=500)


@ui_sap_router.patch("/api/picklists/{pick_id}")
async def api_update_picklist(pick_id: int, request: Request):
    if not sap_client.is_authenticated:
        sap_client.login()

    try:
        payload = await request.json()
        resp = sap_client.session.patch(
            f"{sap_client.base_url}/PickLists({pick_id})",
            json=payload,
            verify=False,
            timeout=30
        )
        if resp.status_code == 204:
            return JSONResponse({"ok": True})
        return JSONResponse(
            {"error": {"message": {"value": resp.text}}},
            status_code=resp.status_code
        )
    except Exception as e:
        return JSONResponse({"error": {"message": {"value": str(e)}}}, status_code=500)


@ui_sap_router.post("/api/deliveries")
async def api_create_delivery(request: Request):

    if not sap_client.is_authenticated:
        sap_client.login()

    try:
        payload = await request.json()
        resp = sap_client.session.post(
            f"{sap_client.base_url}/DeliveryNotes",
            json=payload,
            verify=False,
            timeout=30
        )
        if resp.status_code == 201:
            return JSONResponse(resp.json(), status_code=201)
        return JSONResponse(
            {"error": {"message": {"value": resp.text}}},
            status_code=resp.status_code
        )
    except Exception as e:
        return JSONResponse({"error": {"message": {"value": str(e)}}}, status_code=500)

@ui_sap_router.get("/picklists/test", name="picklists_list__test")
async def picklists_list_test(request: Request):
    data = sap_client.get_all_pick_lists()
    return JSONResponse(content=data)

@ui_sap_router.get("/picklists", name="picklists_list")
async def picklists_list(request: Request):
    data = sap_client.get_all_pick_lists()
    return templates.TemplateResponse("picklists.html", _ctx(request, all_picklists=data))

@ui_sap_router.get("/picklists/first", name="picklists_first")
async def picklist_detail_first(request: Request):
    doc = sap_client.get_first_pick_list()
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=doc))

# test
# @ui_sap_router.get("/picklists/first/test", name="picklists_first_test")
# async def picklist_detail_first_test(request: Request):
#     doc = sap_client.get_first_pick_list()
#     return JSONResponse(content=doc)

@ui_sap_router.get("/picklists/last", name="picklists_last")
async def picklist_detail_last(request: Request):
    doc = sap_client.get_last_pick_list()
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=doc))

# #test
# @ui_sap_router.get("/picklists/last/test", name="picklists_last_test")
# async def picklist_detail_last_test(request: Request):
#     doc = sap_client.get_last_pick_list()
#     return JSONResponse(content=doc)

# #test
# @ui_sap_router.get("/picklists/{id}/next/test", name="picklist_next_test")
# async def picklist_detail_next_test(request: Request, id: int):
#     doc = sap_client.get_adjacent_pick_list(id, direction="next")
#
#     return JSONResponse(content=doc)

@ui_sap_router.get("/picklists/{id}/next", name="picklist_next")
async def picklist_detail_next(request: Request, id: int):
    picklist = sap_client.get_adjacent_pick_list(id, direction="next")
    if not picklist:
        return RedirectResponse(f"/picklists/{id}")

    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=picklist))

@ui_sap_router.get("/picklists/{id}/prev", name="picklist_prev")
async def picklist_detail_prev(request: Request, id: int):
    picklist = sap_client.get_adjacent_pick_list(id, direction="prev")
    if not picklist:
        return RedirectResponse(f"/picklists/{id}")
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=picklist))

@ui_sap_router.get("/picklists/{id}/test", name="picklist_detail_test")
async def picklist_detail_test(request: Request, id: int):
    doc = sap_client.get_pick_list_by_id(id)
    return JSONResponse(content=doc)

@ui_sap_router.get("/picklists/{id}", name="picklist_detail")
async def picklist_detail(request: Request, id: int):
    doc = sap_client.get_pick_list_by_id(id)
    return templates.TemplateResponse("picklist.html", _ctx(request, picklist=doc))



# ══════════════════════════════════════════════════════
# DELIVERIES
# ══════════════════════════════════════════════════════
#
#
# #test
# @ui_sap_router.get("/deliveries/test", name="deliveries_list_test")
# async def deliveries_list_test(request: Request):
#     data = sap_client.get_deliveries()
#     return JSONResponse(content={"data": data})
#
# #test
# @ui_sap_router.get("/deliveries/search/test", name="deliveries_list_test_search")
# async def deliveries_list_search_test(request: Request, search: str = 'cust'):
#     data = sap_client.get_all_deliveries_by_market(search=search)
#     return JSONResponse(content={"data": data})

@ui_sap_router.get("/deliveries/market/search", name="deliveries_list_market_search")
async def deliveries_list_market(request: Request, search: str = ''):
    data = sap_client.get_all_deliveries_by_market(search=search)
    return JSONResponse(content={"data": data})

@ui_sap_router.get("/deliveries/market", name="deliveries_list_market")
async def deliveries_list_market(request: Request):
    data = sap_client.get_all_deliveries()
    return templates.TemplateResponse("deliveries_by_market.html", {"request": request})

@ui_sap_router.get("/deliveries", name="deliveries_list")
async def deliveries_list(request: Request):
    data = sap_client.get_all_deliveries()
    return templates.TemplateResponse("deliveries.html", _ctx(request, all_deliveries=data))

@ui_sap_router.get("/deliveries/first", name="order_first")
async def sales_order_first(request: Request):
    doc = sap_client.get_first_delivery()
    # return JSONResponse(content={"data": doc})

    return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))

@ui_sap_router.get("/deliveries/last", name="order_last")
async def sales_order_last(request: Request):
    doc = sap_client.get_last_delivery()
    return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))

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
    logger.debug(doc)
    # return templates.TemplateResponse("delivery.html", _ctx(request, delivery=doc))

# @ui_sap_router.get("/deliveries/{id}/test", name="delivery_detail_test")
# async def delivery_detail_test(request: Request, id: int):
#     doc = sap_client.get_delivery_by_id(id)
#     return JSONResponse(content=doc)


# ══════════════════════════════════════════════════════
# A/R INVOICES
# ══════════════════════════════════════════════════════

# test
@ui_sap_router.get("/invoices/first/test", name="invoice_detail_first_test")
async def invoice_detail_test(request: Request):
    doc = sap_client.get_first_invoices()
    return JSONResponse(content=doc)

# test
@ui_sap_router.get("/invoices/last/test", name="invoice_detail_adjacent_last_test")
async def invoice_detail_test(request: Request):
    doc = sap_client.get_last_invoices()
    return JSONResponse(content=doc)

# test
@ui_sap_router.get("/invoices/{id}/next/test", name="invoice_detail_adjacent_next_test")
async def invoice_detail_test(request: Request, id: int):
    doc = sap_client.get_adjacent_invoices(id, direction="next")
    return JSONResponse(content=doc)

# test
@ui_sap_router.get("/invoices/{id}/prev/test", name="invoice_detail_adjacent_prev_test")
async def invoice_detail_test(request: Request, id: int):
    doc = sap_client.get_adjacent_invoices(id, direction="prev")
    return JSONResponse(content=doc)

# test
@ui_sap_router.get("/invoices/test", name="invoices_list_test")
async def invoices_list_test(request: Request):
    data = sap_client.get_all_invoices()
    return JSONResponse(content=data)

# test
@ui_sap_router.get("/invoices/{id}/test", name="invoice_detail_test")
async def invoice_detail_test(request: Request, id: int):
    doc = sap_client.get_invoices_by_id(id)
    return JSONResponse(content=doc)


@ui_sap_router.get("/invoices", name="invoices_list")
async def invoices_list(request: Request):
    data = sap_client.get_all_invoices()
    return templates.TemplateResponse("invoices.html", _ctx(request, all_invoices=data))

@ui_sap_router.get("/invoices/first", name="invoice_detail_first")
async def invoice_detail_first(request: Request):
    doc = sap_client.get_first_invoices()
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))

@ui_sap_router.get("/invoices/last", name="invoice_detail_last")
async def invoice_detail_last(request: Request):
    doc = sap_client.get_last_invoices()
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))

@ui_sap_router.get("/invoices/{id}/next", name="invoice_detail_next")
async def invoice_detail_next(request: Request, id: int):
    doc = sap_client.get_adjacent_invoices(id, direction="next")
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))

@ui_sap_router.get("/invoices/{id}/prev", name="invoice_detail_prev")
async def invoice_detail_prev(request: Request, id: int):
    doc = sap_client.get_adjacent_invoices(id, direction="prev")
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))

@ui_sap_router.get("/invoices/{id}", name="invoice_detail")
async def invoice_detail(request: Request, id: int):
    doc = sap_client.get_invoices_by_id(id)
    return templates.TemplateResponse("invoice.html", _ctx(request, invoice=doc))

# ══════════════════════════════════════════════════════
# CREDIT MEMOS
# ══════════════════════════════════════════════════════

# #test
# @ui_sap_router.get("/credit-memos/test", name="credit_memos_list_test")
# async def credit_memos_list_test(request: Request):
#     data = sap_client.get_all_credit_memos()
#     return JSONResponse(content=data)

@ui_sap_router.get("/credit-memos/test", name="credit_memos_list")
async def credit_memos_list(request: Request):
    data = sap_client.get_all_credit_memos()
    return JSONResponse(content=data)

@ui_sap_router.get("/credit-memos/", name="credit_memo_from_invoice")
async def credit_memo_invoice_detail(request: Request, from_invoice: int):
    doc = sap_client.get_credit_memo_by_id(from_invoice)
    return templates.TemplateResponse("credit_memo.html", _ctx(request, credit_memo=doc))

@ui_sap_router.get("/credit-memos", name="credit_memos_list")
async def credit_memos_list(request: Request):
    data = sap_client.get_all_credit_memos()
    return templates.TemplateResponse("credit_memos.html", _ctx(request, all_credit_memos=data))

@ui_sap_router.get("/credit-memos/{id}", name="credit_memo_detail")
async def credit_memo_detail(request: Request, id: int):
    doc = sap_client.get_credit_memo_by_id(id)
    return templates.TemplateResponse("credit_memo.html", _ctx(request, credit_memo=doc))

# ══════════════════════════════════════════════════════
# DEBIT MEMOS
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/debit-memos", name="debit_memos_list")
async def debit_memos_list(request: Request):
    data = sap_client.get_all_debit_memos()
    return templates.TemplateResponse("debit_memos.html", _ctx(request, all_debit_memos=data))


@ui_sap_router.get("/debit-memos/{id}", name="debit_memo_detail")
async def debit_memo_detail(request: Request, id: int):
    doc = sap_client.get_debit_memo_by_id(id)
    return templates.TemplateResponse("debit_memo.html", _ctx(request, debit_memo=doc))


# ══════════════════════════════════════════════════════
# DOCUMENT CHAIN — view full trail for a Sales Order
# ══════════════════════════════════════════════════════

@ui_sap_router.get("/chain/{id}", name="document_chain")
async def document_chain(request: Request, id: int):
    # chain = sap_client.get_document_chain(id, doc_type="order")
    chain = None
    return templates.TemplateResponse("document_chain.html", _ctx(request, chain=chain))
