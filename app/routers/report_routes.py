"""
PDF Report Download Routes
Add these to your router alongside ui_sap_routes.py

Usage: GET /reports/sales-order/123/pdf  → downloads PDF
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.utils.sap_client import sap_client
from app.utils.report_generator import (
    generate_sales_order_pdf,
    generate_delivery_pdf,
    generate_invoice_pdf,
    generate_credit_memo_pdf,
    generate_debit_memo_pdf,
    generate_pick_list_pdf,
)

report_router = APIRouter(prefix="/reports")


def _pdf_response(pdf_bytes: bytes, filename: str) -> Response:
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename={filename}"}
    )


@report_router.get("/sales-order/{doc_entry}/pdf")
async def sales_order_pdf(doc_entry: int):
    data = sap_client.get_sales_order_by_id(doc_entry)
    if not data:
        raise HTTPException(404, "Sales order not found")
    return _pdf_response(generate_sales_order_pdf(data), f"SO-{data.get('DocNum')}.pdf")


@report_router.get("/delivery/{doc_entry}/pdf")
async def delivery_pdf(doc_entry: int):
    data = sap_client.get_delivery_by_id(doc_entry)
    if not data:
        raise HTTPException(404, "Delivery not found")
    return _pdf_response(generate_delivery_pdf(data), f"DN-{data.get('DocNum')}.pdf")


@report_router.get("/invoice/{doc_entry}/pdf")
async def invoice_pdf(doc_entry: int):
    data = sap_client.get_invoice_by_id(doc_entry)
    if not data:
        raise HTTPException(404, "Invoice not found")
    return _pdf_response(generate_invoice_pdf(data), f"INV-{data.get('DocNum')}.pdf")


@report_router.get("/credit-memo/{doc_entry}/pdf")
async def credit_memo_pdf(doc_entry: int):
    data = sap_client.get_credit_memo_by_id(doc_entry)
    if not data:
        raise HTTPException(404, "Credit memo not found")
    return _pdf_response(generate_credit_memo_pdf(data), f"CM-{data.get('DocNum')}.pdf")


@report_router.get("/debit-memo/{doc_entry}/pdf")
async def debit_memo_pdf(doc_entry: int):
    data = sap_client.get_debit_memo_by_id(doc_entry)
    if not data:
        raise HTTPException(404, "Debit memo not found")
    return _pdf_response(generate_debit_memo_pdf(data), f"DM-{data.get('DocNum')}.pdf")


@report_router.get("/pick-list/{absolute_entry}/pdf")
async def pick_list_pdf(absolute_entry: int):
    data = sap_client.get_pick_list_by_id(absolute_entry)
    if not data:
        raise HTTPException(404, "Pick list not found")
    return _pdf_response(generate_pick_list_pdf(data), f"PL-{absolute_entry}.pdf")
