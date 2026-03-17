"""
Crystal Reports Equivalent — PDF Report Generator
Uses ReportLab to generate printable documents for:
  - Sales Orders
  - Pick Lists
  - Delivery Notes
  - A/R Invoices
  - Credit Memos
  - Debit Memos

Install: pip install reportlab --break-system-packages

Usage in route:
    from app.utils.report_generator import generate_sales_order_pdf
    pdf_bytes = generate_sales_order_pdf(sales_order_data)
    return Response(content=pdf_bytes, media_type="application/pdf",
                    headers={"Content-Disposition": f"inline; filename=SO-{doc_num}.pdf"})
"""
from io import BytesIO
from datetime import datetime
from typing import Dict, Any, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph,
    Spacer, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT


# ──────────────────────────────────────────────
# Shared styles & colors
# ──────────────────────────────────────────────
PRIMARY = colors.HexColor("#1a56db")
HEADER_BG = colors.HexColor("#1e3a5f")
ROW_ALT = colors.HexColor("#f3f4f6")
BORDER = colors.HexColor("#d1d5db")
TEXT_DARK = colors.HexColor("#111827")
TEXT_MUTED = colors.HexColor("#6b7280")

styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    "DocTitle", parent=styles["Heading1"],
    fontSize=18, textColor=colors.white, spaceAfter=4, alignment=TA_LEFT
)
subtitle_style = ParagraphStyle(
    "DocSubtitle", parent=styles["Normal"],
    fontSize=9, textColor=colors.HexColor("#93c5fd"), spaceAfter=2
)
normal_style = ParagraphStyle(
    "Normal2", parent=styles["Normal"],
    fontSize=9, textColor=TEXT_DARK
)
label_style = ParagraphStyle(
    "Label", parent=styles["Normal"],
    fontSize=8, textColor=TEXT_MUTED, spaceAfter=1
)
value_style = ParagraphStyle(
    "Value", parent=styles["Normal"],
    fontSize=9, textColor=TEXT_DARK, fontName="Helvetica-Bold"
)
total_style = ParagraphStyle(
    "Total", parent=styles["Normal"],
    fontSize=11, textColor=TEXT_DARK, fontName="Helvetica-Bold", alignment=TA_RIGHT
)
footer_style = ParagraphStyle(
    "Footer", parent=styles["Normal"],
    fontSize=7, textColor=TEXT_MUTED, alignment=TA_CENTER
)


def _fmt_date(val: Optional[str]) -> str:
    if not val:
        return "—"
    try:
        return datetime.strptime(val[:10], "%Y-%m-%d").strftime("%b %d, %Y")
    except Exception:
        return val


def _fmt_currency(val) -> str:
    try:
        return f"₱ {float(val):,.2f}"
    except Exception:
        return str(val or "—")


def _fmt_qty(val) -> str:
    try:
        v = float(val)
        return f"{v:,.4f}".rstrip('0').rstrip('.')
    except Exception:
        return str(val or "—")


# ──────────────────────────────────────────────
# Base builder
# ──────────────────────────────────────────────

def _build_pdf(elements, filename: str = "document.pdf") -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=20 * mm,
        title=filename
    )
    doc.build(elements, onFirstPage=_add_page_number, onLaterPages=_add_page_number)
    return buffer.getvalue()


def _add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(TEXT_MUTED)
    canvas.drawRightString(
        A4[0] - 15 * mm,
        10 * mm,
        f"Page {doc.page}"
    )
    canvas.drawString(
        15 * mm,
        10 * mm,
        f"Printed: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    canvas.restoreState()


def _header_block(doc_type: str, doc_num: str, doc_status: str = "") -> list:
    """Blue header band with document type and number."""
    status_color = {
        "Open": "#22c55e", "Closed": "#6b7280", "Cancelled": "#ef4444"
    }.get(doc_status, "#f59e0b")

    header_data = [[
        Paragraph(f"<b>{doc_type}</b>", title_style),
        Paragraph(f"<font color='#93c5fd'>Document #:</font> <b><font color='white'>{doc_num}</font></b>", subtitle_style),
    ]]
    t = Table(header_data, colWidths=["*", 80 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HEADER_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, -1), 8),
        ("RIGHTPADDING", (-1, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]))
    return [t, Spacer(1, 4 * mm)]


def _info_grid(fields: list) -> Table:
    """
    Render a 4-column info grid. fields = [(label, value), ...]
    Pairs are placed side by side.
    """
    rows = []
    row = []
    for i, (label, value) in enumerate(fields):
        row.append(Paragraph(label, label_style))
        row.append(Paragraph(str(value or "—"), value_style))
        if len(row) == 4:
            rows.append(row)
            row = []
    if row:
        while len(row) < 4:
            row.append(Paragraph("", label_style))
        rows.append(row)

    t = Table(rows, colWidths=[30 * mm, 60 * mm, 30 * mm, 60 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def _lines_table(lines: list, columns: list, col_widths: list) -> Table:
    """Render document lines table."""
    header_row = [Paragraph(f"<b>{c}</b>", ParagraphStyle(
        "TH", parent=styles["Normal"], fontSize=8,
        textColor=colors.white, fontName="Helvetica-Bold"
    )) for c in columns]

    data = [header_row]
    for i, line in enumerate(lines):
        row_bg = ROW_ALT if i % 2 == 0 else colors.white
        data.append(line)

    t = Table(data, colWidths=col_widths, repeatRows=1)

    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [ROW_ALT, colors.white]),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.3, BORDER),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


def _totals_block(doc_total, vat_amount=None, freight=None) -> Table:
    rows = []
    if freight:
        rows.append(["Freight:", _fmt_currency(freight)])
    if vat_amount:
        rows.append(["VAT:", _fmt_currency(vat_amount)])
    rows.append(["", ""])
    rows.append([
        Paragraph("<b>TOTAL</b>", ParagraphStyle("TL", parent=styles["Normal"], fontSize=11, fontName="Helvetica-Bold", alignment=TA_RIGHT)),
        Paragraph(f"<b>{_fmt_currency(doc_total)}</b>", ParagraphStyle("TV", parent=styles["Normal"], fontSize=13, fontName="Helvetica-Bold", alignment=TA_RIGHT, textColor=PRIMARY))
    ])

    t = Table(rows, colWidths=["*", 55 * mm])
    t.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LINEABOVE", (0, -1), (-1, -1), 1, PRIMARY),
    ]))
    return t


# ══════════════════════════════════════════════════════
# PUBLIC REPORT FUNCTIONS
# ══════════════════════════════════════════════════════

def generate_sales_order_pdf(data: Dict) -> bytes:
    doc_num = data.get("DocNum", "—")
    elements = []

    elements += _header_block("SALES ORDER", str(doc_num), data.get("DocStatus", ""))

    elements.append(_info_grid([
        ("Customer Code:", data.get("CardCode")),
        ("Customer Name:", data.get("CardName")),
        ("Posting Date:", _fmt_date(data.get("DocDate"))),
        ("Delivery Date:", _fmt_date(data.get("DocDueDate"))),
        ("Sales Person:", data.get("SalesPersonCode")),
        ("TIN:", data.get("LicTradNum")),
        ("Address:", data.get("Address")),
        ("Remarks:", data.get("Comments")),
    ]))
    elements.append(Spacer(1, 4 * mm))

    lines = data.get("DocumentLines", [])
    line_rows = []
    for ln in lines:
        line_rows.append([
            Paragraph(str(ln.get("LineNum", "")), normal_style),
            Paragraph(str(ln.get("ItemCode", "")), normal_style),
            Paragraph(str(ln.get("ItemDescription", "")), normal_style),
            Paragraph(_fmt_qty(ln.get("Quantity")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(ln.get("UnitOfMeasure", ""), normal_style),
            Paragraph(_fmt_currency(ln.get("Price")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(_fmt_currency(ln.get("LineTotal")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
        ])

    elements.append(_lines_table(
        line_rows,
        ["#", "Item Code", "Description", "Qty", "UOM", "Unit Price", "Total"],
        [10 * mm, 25 * mm, 65 * mm, 15 * mm, 12 * mm, 25 * mm, 28 * mm]
    ))
    elements.append(Spacer(1, 4 * mm))
    elements.append(_totals_block(data.get("DocTotal"), data.get("VatSum"), data.get("TotalExpnsFC")))
    elements.append(Spacer(1, 8 * mm))
    elements.append(Paragraph("_" * 30 + "          " + "_" * 30, normal_style))
    elements.append(Paragraph("Prepared by                              Approved by", label_style))

    return _build_pdf(elements, f"SO-{doc_num}.pdf")


def generate_delivery_pdf(data: Dict) -> bytes:
    doc_num = data.get("DocNum", "—")
    elements = []

    elements += _header_block("DELIVERY NOTE", str(doc_num), data.get("DocStatus", ""))

    elements.append(_info_grid([
        ("Customer Code:", data.get("CardCode")),
        ("Customer Name:", data.get("CardName")),
        ("Posting Date:", _fmt_date(data.get("DocDate"))),
        ("Delivery Date:", _fmt_date(data.get("DocDueDate"))),
        ("Ship To:", data.get("Address")),
        ("TIN:", data.get("LicTradNum")),
        ("Sales Person:", data.get("SalesPersonCode")),
        ("Remarks:", data.get("Comments")),
    ]))
    elements.append(Spacer(1, 4 * mm))

    lines = data.get("DocumentLines", [])
    line_rows = []
    for ln in lines:
        line_rows.append([
            Paragraph(str(ln.get("LineNum", "")), normal_style),
            Paragraph(str(ln.get("ItemCode", "")), normal_style),
            Paragraph(str(ln.get("ItemDescription", "")), normal_style),
            Paragraph(_fmt_qty(ln.get("Quantity")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(ln.get("UnitOfMeasure", ""), normal_style),
            Paragraph(_fmt_currency(ln.get("Price")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(str(ln.get("WarehouseCode", "")), normal_style),
        ])

    elements.append(_lines_table(
        line_rows,
        ["#", "Item Code", "Description", "Qty", "UOM", "Price", "WH"],
        [10 * mm, 25 * mm, 65 * mm, 15 * mm, 12 * mm, 25 * mm, 28 * mm]
    ))
    elements.append(Spacer(1, 4 * mm))
    elements.append(_totals_block(data.get("DocTotal"), data.get("VatSum")))
    elements.append(Spacer(1, 8 * mm))
    elements.append(Paragraph("_" * 30 + "          " + "_" * 30, normal_style))
    elements.append(Paragraph("Received by                              Delivered by", label_style))

    return _build_pdf(elements, f"DN-{doc_num}.pdf")


def generate_invoice_pdf(data: Dict) -> bytes:
    doc_num = data.get("DocNum", "—")
    elements = []

    elements += _header_block("A/R INVOICE", str(doc_num), data.get("DocStatus", ""))

    elements.append(_info_grid([
        ("Bill To:", data.get("CardCode")),
        ("Customer Name:", data.get("CardName")),
        ("Invoice Date:", _fmt_date(data.get("DocDate"))),
        ("Due Date:", _fmt_date(data.get("DocDueDate"))),
        ("TIN:", data.get("LicTradNum")),
        ("Payment Terms:", data.get("PaymentGroupCode")),
        ("Address:", data.get("Address")),
        ("Remarks:", data.get("Comments")),
    ]))
    elements.append(Spacer(1, 4 * mm))

    lines = data.get("DocumentLines", [])
    line_rows = []
    for ln in lines:
        line_rows.append([
            Paragraph(str(ln.get("LineNum", "")), normal_style),
            Paragraph(str(ln.get("ItemCode", "")), normal_style),
            Paragraph(str(ln.get("ItemDescription", "")), normal_style),
            Paragraph(_fmt_qty(ln.get("Quantity")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(_fmt_currency(ln.get("Price")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(str(ln.get("TaxCode", "")), normal_style),
            Paragraph(_fmt_currency(ln.get("LineTotal")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
        ])

    elements.append(_lines_table(
        line_rows,
        ["#", "Item Code", "Description", "Qty", "Unit Price", "Tax", "Total"],
        [10 * mm, 25 * mm, 60 * mm, 15 * mm, 28 * mm, 15 * mm, 27 * mm]
    ))
    elements.append(Spacer(1, 4 * mm))
    elements.append(_totals_block(data.get("DocTotal"), data.get("VatSum"), data.get("TotalExpnsFC")))
    elements.append(Spacer(1, 8 * mm))

    # Payment instructions note
    elements.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
    elements.append(Spacer(1, 2 * mm))
    elements.append(Paragraph(
        "Please remit payment to the account on file. For inquiries, contact your account representative.",
        footer_style
    ))

    return _build_pdf(elements, f"INV-{doc_num}.pdf")


def generate_credit_memo_pdf(data: Dict) -> bytes:
    doc_num = data.get("DocNum", "—")
    elements = []

    elements += _header_block("A/R CREDIT MEMO", str(doc_num), data.get("DocStatus", ""))

    elements.append(_info_grid([
        ("Customer Code:", data.get("CardCode")),
        ("Customer Name:", data.get("CardName")),
        ("Credit Date:", _fmt_date(data.get("DocDate"))),
        ("Ref Invoice:", data.get("BaseRef", "—")),
        ("Address:", data.get("Address")),
        ("Remarks:", data.get("Comments")),
    ]))
    elements.append(Spacer(1, 4 * mm))

    lines = data.get("DocumentLines", [])
    line_rows = []
    for ln in lines:
        line_rows.append([
            Paragraph(str(ln.get("LineNum", "")), normal_style),
            Paragraph(str(ln.get("ItemCode", "")), normal_style),
            Paragraph(str(ln.get("ItemDescription", "")), normal_style),
            Paragraph(_fmt_qty(ln.get("Quantity")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(_fmt_currency(ln.get("Price")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(_fmt_currency(ln.get("LineTotal")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
        ])

    elements.append(_lines_table(
        line_rows,
        ["#", "Item Code", "Description", "Qty", "Unit Price", "Amount"],
        [10 * mm, 28 * mm, 72 * mm, 16 * mm, 28 * mm, 26 * mm]
    ))
    elements.append(Spacer(1, 4 * mm))
    elements.append(_totals_block(data.get("DocTotal"), data.get("VatSum")))

    return _build_pdf(elements, f"CM-{doc_num}.pdf")


def generate_debit_memo_pdf(data: Dict) -> bytes:
    doc_num = data.get("DocNum", "—")
    elements = []

    elements += _header_block("DEBIT MEMO", str(doc_num), data.get("DocStatus", ""))

    elements.append(_info_grid([
        ("Customer Code:", data.get("CardCode")),
        ("Customer Name:", data.get("CardName")),
        ("Date:", _fmt_date(data.get("DocDate"))),
        ("Reference:", data.get("NumAtCard", "—")),
        ("Remarks:", data.get("Comments")),
    ]))
    elements.append(Spacer(1, 4 * mm))

    lines = data.get("DocumentLines", [])
    line_rows = []
    for ln in lines:
        line_rows.append([
            Paragraph(str(ln.get("LineNum", "")), normal_style),
            Paragraph(str(ln.get("ItemCode", "")), normal_style),
            Paragraph(str(ln.get("ItemDescription", "")), normal_style),
            Paragraph(_fmt_qty(ln.get("Quantity")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(_fmt_currency(ln.get("Price")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(_fmt_currency(ln.get("LineTotal")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
        ])

    elements.append(_lines_table(
        line_rows,
        ["#", "Item Code", "Description", "Qty", "Unit Price", "Amount"],
        [10 * mm, 28 * mm, 72 * mm, 16 * mm, 28 * mm, 26 * mm]
    ))
    elements.append(Spacer(1, 4 * mm))
    elements.append(_totals_block(data.get("DocTotal"), data.get("VatSum")))

    return _build_pdf(elements, f"DM-{doc_num}.pdf")


def generate_pick_list_pdf(data: Dict) -> bytes:
    doc_num = data.get("Absoluteentry", "—")
    elements = []

    elements += _header_block("PICK LIST", str(doc_num))

    elements.append(_info_grid([
        ("Pick List Name:", data.get("Name")),
        ("Pick Date:", _fmt_date(data.get("PickDate"))),
        ("Owner:", data.get("OwnerCode")),
        ("Status:", data.get("Status", "—")),
    ]))
    elements.append(Spacer(1, 4 * mm))

    lines = data.get("PickListsLines", [])
    line_rows = []
    for ln in lines:
        line_rows.append([
            Paragraph(str(ln.get("LineNumber", "")), normal_style),
            Paragraph(str(ln.get("ItemCode", "")), normal_style),
            Paragraph(str(ln.get("ItemDescription", "")), normal_style),
            Paragraph(_fmt_qty(ln.get("RequiredQty")), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(_fmt_qty(ln.get("PickedQuantity", 0)), ParagraphStyle("R", parent=normal_style, alignment=TA_RIGHT)),
            Paragraph(str(ln.get("WarehouseCode", "")), normal_style),
            Paragraph("____", normal_style),  # Physical count column
        ])

    elements.append(_lines_table(
        line_rows,
        ["#", "Item Code", "Description", "Required Qty", "Picked Qty", "WH", "Actual"],
        [10 * mm, 25 * mm, 60 * mm, 22 * mm, 20 * mm, 15 * mm, 15 * mm]
    ))
    elements.append(Spacer(1, 8 * mm))
    elements.append(Paragraph("_" * 30 + "          " + "_" * 30, normal_style))
    elements.append(Paragraph("Picker's Signature                       Checker's Signature", label_style))

    return _build_pdf(elements, f"PL-{doc_num}.pdf")
