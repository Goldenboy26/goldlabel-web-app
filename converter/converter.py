import csv
import os
import pprint
import traceback
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from io import StringIO
from zipfile import ZipFile

import pandas as pd
import rarfile
from dotenv import load_dotenv

from backend.otmf import _otmf_uuid, _otmf_user_name, _get_otmf_models, _otmf_commit, _otmf_flush, _otmf_rollback, \
    _otmf_execute, OTMF_COUNTER_KEY
from converter.customers_map import SUPER_8, EVER_PLUS_STORES, SM_STORES, ULTRAMEGA_STORES, SUY_SING_STORES
from converter.original_price import EVER_ITEMS, PUREGOLD_ITEMS, SUPER8_ITEMS, ULTRAMEGA_ITEMS, WALTERMART_ITEMS, \
    SHOPEE_PRICE, LAZADA_PRICE, TIKTOK_PRICE, SUY_SING_PRICE, SM_PRICE, ALFAMART_PRICE
from converter.sku import PRODUCTS

load_dotenv()

DEBUGGING = os.getenv("DEBUGGING", "True") in (True, 1)

po_groups = {}
po_child_group = {}
article_nodes = {}
STOP_WORDS = {
    "highway", "road", "rd", "street", "st",
    "avenue", "ave.", "blvd", "extension", "ave", "city"
}

def to_float(val):
    if val is None:
        return 0.0
    return float(str(val).replace(",", "").strip())

def set_sub_element(parent_element, tag_name, set_value):
    ET.SubElement(parent_element, tag_name).text = str(set_value or '')

async def get_excel_file(file_name, skip_rows=0):
    file_name.file.seek(0)
    return pd.read_excel(BytesIO(await file_name.read()), header=0, skiprows=skip_rows, dtype=str)


def get_name(row, name):
    elem = row.find(name)
    if elem is not None and elem.text is not None:
        return elem.text.strip()
    return ""


def transformDateTime(date):
    return datetime.strptime(date, "%m/%d/%Y %I:%M:%S %p")


def transformDateTime2(date):
    return datetime.strptime(date, "%d %b %Y %H:%M")


def transformDateTime3(date):
    return datetime.strptime(date, "%Y-%m-%d %H:%M")


def transformDateTime4(date):
    return datetime.strptime(date, "%Y-%m-%d %H:%M:%S")


def transformDateSlashes(date):
    dt = datetime.strptime(date, "%m/%d/%Y")
    return dt.strftime("%Y-%m-%d")


def transformDateTimeISO(date_string):
    if not date_string or date_string.strip() == "":
        return datetime.now().strftime("%Y-%m-%d")

    try:
        dt = None

        if 'T' in date_string:
            dt = datetime.fromisoformat(date_string)
        else:
            formats_to_try = [
                "%Y-%m-%d %H:%M:%S",
                "%Y%m%d%H%M%S",
                "%Y%m%d",
                "%d/%m/%Y %H:%M:%S",
                "%m/%d/%Y %H:%M:%S",
                "%Y-%m-%d"
            ]

            for fmt in formats_to_try:
                try:
                    dt = datetime.strptime(date_string, fmt)
                    break
                except ValueError:
                    continue

        if dt:
            return dt.strftime("%Y-%m-%d")

        return datetime.now().strftime("%Y-%m-%d")

    except Exception as e:
        return datetime.now().strftime("%Y-%m-%d")


def normalize(text):
    words = text.lower().replace("-", " ").split()
    words = [w for w in words if w not in STOP_WORDS]
    return "".join(words)

def normalize_name(name):
    return "".join(str(name or "").split()).casefold()

async def process_data(selected_file):
    content = await selected_file.read()
    selected_file.file.seek(0)
    tree = ET.parse(BytesIO(content))
    return tree.getroot()


def success_response(selected_file, xml_root):
    xml_bytes = BytesIO()
    output_file = f"{selected_file.filename}_converted.xml"
    ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
    xml_content = xml_bytes.getvalue()
    return ("Success", f"Converted file saved:\n{output_file}", xml_content)


def failed_conversion_message(e):
    if DEBUGGING:
        return ("Error", f"Conversion failed!", None)
    else:
        return ("Error", f"Conversion failed: {e}", None)



async def tiktok_excel_to_xml(selected_file, db_session=None, current_user=None):
    """Convert TikTok Excel and assign OTMF numbers inside this function."""
    if db_session is None:
        return (
            "Error",
            "OTMF tracking requires a SQLAlchemy database session. "
            "Pass db_session from your FastAPI endpoint.",
            None,
        )

    tracking_started = False
    try:
        from sqlalchemy import select, update

        OTMFCounter, OTMFTransaction, OTMFTransactionHistory = _get_otmf_models()
        batch_id = _otmf_uuid.uuid4()
        created_by = _otmf_user_name(current_user)
        seen_sources = set()

        po_groups = {}
        excelTiktokFile = await get_excel_file(selected_file, [1])
        excelTiktokFile.columns = (
            excelTiktokFile.columns
            .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
        )

        xmlTiktok = excelTiktokFile.to_xml(index=False)
        parsedTiktok = ET.fromstring(xmlTiktok)

        for row in parsedTiktok.findall('row'):
            key = (
                get_name(row, 'OrderID'),
                get_name(row, 'Recipient'),
                get_name(row, 'CreatedTime'),
                get_name(row, 'BuyerUsername'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (OrderId, Recipient, CreatedTime, BuyerName), rows in po_groups.items():
            source_order_no = str(OrderId or '').strip()
            card_code = 'C26-02911'
            customer_name = 'TK - ABCD 3'
            if not source_order_no:
                raise ValueError("A TikTok document is missing its OrderID.")

            source_key = ("tiktok", source_order_no, card_code)
            if source_key in seen_sources:
                raise ValueError(f"Duplicate TikTok source order in file: {source_order_no}")
            seen_sources.add(source_key)

            # Find an existing source order before reserving another number.
            tracking_started = True
            existing_stmt = (
                select(OTMFTransaction)
                .where(
                    OTMFTransaction.platform == "tiktok",
                    OTMFTransaction.source_order_no == source_order_no,
                    OTMFTransaction.card_code == card_code,
                )
                .with_hint(
                    OTMFTransaction.__table__,
                    "WITH (UPDLOCK, HOLDLOCK)",
                    dialect_name="mssql",
                )
            )
            existing_result = await _otmf_execute(db_session, existing_stmt)
            existing = existing_result.scalar_one_or_none()

            if existing is not None:
                otmf_no = int(existing.otmf_no)
                if existing.status == "UPLOADED_TO_SAP":
                    raise ValueError(
                        f"TikTok order {source_order_no} was already uploaded to SAP "
                        f"under OTMF {otmf_no}; duplicate upload was blocked."
                    )
                transaction_id = existing.id
                history_status = existing.status
                history_remarks = (
                    f"Existing TikTok transaction reused. File: "
                    f"{selected_file.filename}; batch: {batch_id}."
                )
            else:
                counter_result = await _otmf_execute(
                    db_session,
                    update(OTMFCounter)
                    .where(OTMFCounter.counter_key == OTMF_COUNTER_KEY)
                    .values(last_number=OTMFCounter.last_number + 1),
                )
                if counter_result.rowcount != 1:
                    raise RuntimeError(
                        f"OTMF counter '{OTMF_COUNTER_KEY}' is missing or not initialized."
                    )
                number_result = await _otmf_execute(
                    db_session,
                    select(OTMFCounter.last_number).where(
                        OTMFCounter.counter_key == OTMF_COUNTER_KEY
                    ),
                )
                otmf_no = int(number_result.scalar_one())

                transaction = OTMFTransaction(
                    otmf_no=otmf_no,
                    batch_id=batch_id,
                    platform="tiktok",
                    source_order_no=source_order_no,
                    card_code=card_code,
                    customer_name=customer_name,
                    original_file_name=str(selected_file.filename or '')[:260] or None,
                    status="CONVERTED",
                    created_by=created_by,
                )
                db_session.add(transaction)
                await _otmf_flush(db_session)
                transaction_id = transaction.id
                history_status = "CONVERTED"
                history_remarks = (
                    f"OTMF {otmf_no} assigned during TikTok conversion. "
                    f"Source order: {source_order_no}; batch: {batch_id}."
                )

            db_session.add(
                OTMFTransactionHistory(
                    transaction_id=transaction_id,
                    status=history_status,
                    remarks=history_remarks[:1000],
                    created_by=created_by,
                )
            )

            document = ET.SubElement(xml_root, 'document')
            header = ET.SubElement(document, 'header')
            # SAP documentNumber receives OTMF; source OrderID is retained in DB/Remarks.
            set_sub_element(header, 'documentNumber', otmf_no)
            set_sub_element(header, 'customerName', customer_name)
            set_sub_element(header, 'cardcode', card_code)
            dt = transformDateTime(CreatedTime)
            set_sub_element(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            set_sub_element(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))
            set_sub_element(header, 'ecommerce_sold_to', str(BuyerName))

            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            set_sub_element(importantNotification, 'Remarks', 'TK - ' + source_order_no)

            body = ET.SubElement(document, 'body')
            order_amount = 0
            for row in rows:
                article = ET.SubElement(body, 'article')
                sku_name = get_name(row, 'SellerSKU')
                sku = PRODUCTS.get(sku_name, "UNKNOWN")
                qty = float(get_name(row, 'Quantity') or 0)
                unit_price = float(get_name(row, 'SKUUnitOriginalPrice') or 0)

                price_data = TIKTOK_PRICE.get(sku_name)
                tier_label = None
                if isinstance(price_data, dict):
                    tier_label = price_data.get(f"{unit_price:.2f}")
                elif price_data is not None:
                    tier_label = "regular"

                set_sub_element(article, 'sku', sku)
                set_sub_element(article, 'skuDescription', sku_name)
                set_sub_element(article, 'buyQuantity', str(qty))
                set_sub_element(article, 'buyCost', str(unit_price))
                set_sub_element(article, 'buyUM', 'PCS')
                order_amount += qty * unit_price
            set_sub_element(footer, 'poCost', order_amount)

        # Serialize before committing so a serialization error also rolls back.
        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        await _otmf_commit(db_session)
        tracking_started = False
        return ("Success", f"Converted file saved:\n{output_file}", xml_content)

    except Exception as e:
        if tracking_started:
            try:
                await _otmf_rollback(db_session)
            except Exception:
                traceback.print_exc()
        traceback.print_exc()
        return failed_conversion_message(e)

def build_price_tiers(rows, product_map, name_field = 'itemName', price_field = 'unitPrice'):
    prices = {}

    for row in rows:
        name = get_name(row, name_field)
        price = float(get_name(row, price_field) or 0)
        prices.setdefault(name, set()).add(price)

    tiers = {}
    for sku, prices in prices.items():
        tiers[sku] = {
            "regular": max(prices),
            "special": min(prices)
        }
    return tiers

def classify_price(sku, price, tiers):
    tier = tiers.get(sku)
    if not tier or tier["regular"] == tier["special"]:
        return "regular"

    if price <= tier["special"]:
        return "special"
    elif price >= tier["regular"]:
        return "regular"
    else:
        return "special" if abs(price - tier["special"]) <= abs(price - tier["regular"]) else "regular"

import re

def sanitize_xml_columns(df):
    """Convert DataFrame column names into valid, unique XML element names."""

    used = set()
    new_columns = []

    for column in df.columns:
        name = str(column).strip()

        # Replace invalid XML tag characters with underscores.
        name = re.sub(r'[^A-Za-z0-9_.-]', '_', name)
        name = re.sub(r'_+', '_', name)

        if not name:
            name = 'column'

        # XML element names cannot begin with a number, dot, or hyphen.
        if not re.match(r'^[A-Za-z_]', name):
            name = f'col_{name}'

        # Avoid reserved XML prefixes.
        if name.lower().startswith('xml'):
            name = f'col_{name}'

        # Prevent duplicate column names after sanitization.
        base_name = name
        counter = 2

        while name in used:
            name = f'{base_name}_{counter}'
            counter += 1

        used.add(name)
        new_columns.append(name)

    df = df.copy()
    df.columns = new_columns

    return df

async def lazada_to_xml(selected_file, db_session=None, current_user=None):
    """Convert Lazada Excel and assign OTMF numbers inside this function."""
    if db_session is None:
        return (
            "Error",
            "OTMF tracking requires a SQLAlchemy database session. "
            "Pass db_session from your FastAPI endpoint.",
            None,
        )

    tracking_started = False
    try:
        from sqlalchemy import select, update

        OTMFCounter, OTMFTransaction, OTMFTransactionHistory = _get_otmf_models()
        batch_id = _otmf_uuid.uuid4()
        created_by = _otmf_user_name(current_user)
        seen_sources = set()

        file = await get_excel_file(selected_file)
        if file is None or file.empty:
            raise ValueError("The selected Excel file is empty.")

        file = sanitize_xml_columns(file)
        xmlFile = file.to_xml(index=False, root_name='data', row_name='row')
        parsedFile = ET.fromstring(xmlFile)

        all_rows = parsedFile.findall('row')
        price_tiers = build_price_tiers(all_rows, PRODUCTS)
        po_groups = {}

        for row in parsedFile.findall('row'):
            key = (
                get_name(row, 'orderNumber'),
                'C23-01821',
                'LZ - ABCD 1',
                get_name(row, 'createTime'),
                get_name(row, 'shippingName')
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (orderNumber, customerCode, customerName, createTime, username), rows in po_groups.items():
            source_order_no = str(orderNumber or '').strip()
            card_code = str(customerCode or '').strip()
            if not source_order_no:
                raise ValueError("A Lazada document is missing its orderNumber.")

            source_key = ("lazada", source_order_no, card_code)
            if source_key in seen_sources:
                raise ValueError(f"Duplicate Lazada source order in file: {source_order_no}")
            seen_sources.add(source_key)

            tracking_started = True
            existing_stmt = (
                select(OTMFTransaction)
                .where(
                    OTMFTransaction.platform == "lazada",
                    OTMFTransaction.source_order_no == source_order_no,
                    OTMFTransaction.card_code == card_code,
                )
                .with_hint(
                    OTMFTransaction.__table__,
                    "WITH (UPDLOCK, HOLDLOCK)",
                    dialect_name="mssql",
                )
            )
            existing_result = await _otmf_execute(db_session, existing_stmt)
            existing = existing_result.scalar_one_or_none()

            if existing is not None:
                otmf_no = int(existing.otmf_no)
                if existing.status == "UPLOADED_TO_SAP":
                    raise ValueError(
                        f"Lazada order {source_order_no} was already uploaded to SAP "
                        f"under OTMF {otmf_no}; duplicate upload was blocked."
                    )
                transaction_id = existing.id
                history_status = existing.status
                history_remarks = (
                    f"Existing Lazada transaction reused. File: "
                    f"{selected_file.filename}; batch: {batch_id}."
                )
            else:
                counter_result = await _otmf_execute(
                    db_session,
                    update(OTMFCounter)
                    .where(OTMFCounter.counter_key == OTMF_COUNTER_KEY)
                    .values(last_number=OTMFCounter.last_number + 1),
                )
                if counter_result.rowcount != 1:
                    raise RuntimeError(
                        f"OTMF counter '{OTMF_COUNTER_KEY}' is missing or not initialized."
                    )
                number_result = await _otmf_execute(
                    db_session,
                    select(OTMFCounter.last_number).where(
                        OTMFCounter.counter_key == OTMF_COUNTER_KEY
                    ),
                )
                otmf_no = int(number_result.scalar_one())

                transaction = OTMFTransaction(
                    otmf_no=otmf_no,
                    batch_id=batch_id,
                    platform="lazada",
                    source_order_no=source_order_no,
                    card_code=card_code,
                    customer_name=str(customerName or '')[:200] or None,
                    original_file_name=str(selected_file.filename or '')[:260] or None,
                    status="CONVERTED",
                    created_by=created_by,
                )
                db_session.add(transaction)
                await _otmf_flush(db_session)
                transaction_id = transaction.id
                history_status = "CONVERTED"
                history_remarks = (
                    f"OTMF {otmf_no} assigned during Lazada conversion. "
                    f"Source order: {source_order_no}; batch: {batch_id}."
                )

            db_session.add(
                OTMFTransactionHistory(
                    transaction_id=transaction_id,
                    status=history_status,
                    remarks=history_remarks[:1000],
                    created_by=created_by,
                )
            )

            document = ET.SubElement(xml_root, 'document')
            header = ET.SubElement(document, 'header')
            # SAP documentNumber receives OTMF; source orderNumber is retained in DB/Remarks.
            set_sub_element(header, 'documentNumber', otmf_no)
            set_sub_element(header, 'cardcode', card_code)
            set_sub_element(header, 'CompanyName', customerName)
            dt = transformDateTime2(createTime)
            set_sub_element(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            set_sub_element(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))
            set_sub_element(header, 'ecommerce_sold_to', username)

            document_total = 0.00
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            set_sub_element(importantNotification, 'Remarks', "LZ - " + source_order_no)

            body = ET.SubElement(document, 'body')
            po_child_group = {}
            article_nodes = {}

            for row in rows:
                name = get_name(row, 'itemName')
                sku = PRODUCTS.get(name, "UNKNOWN")
                unit_price = get_name(row, 'unitPrice' or 0)

                tier_label = classify_price(sku, unit_price, price_tiers)
                price_data = LAZADA_PRICE.get(name)
                tier_label = None
                if isinstance(price_data, dict):
                    tier_label = price_data.get(unit_price)

                key = (sku, name)
                if key not in po_child_group:
                    po_child_group[key] = {"qty": 0, "total_price": 0.00, 'price': 0.00}

                po_child_group[key]["qty"] += 1
                price_float = float(unit_price or 0)
                po_child_group[key]["price"] = price_float
                document_total += price_float

                if key in article_nodes:
                    article = article_nodes[key]
                    article.find("buyQuantity").text = str(po_child_group[key]["qty"])
                    article.find("buyCost").text = str(po_child_group[key]["price"])
                    continue

                article = ET.SubElement(body, 'article')
                article_nodes[key] = article
                set_sub_element(article, 'sku', sku)
                set_sub_element(article, 'skuDescription', name)
                set_sub_element(article, 'buyQuantity', '1')
                set_sub_element(article, 'buyCost', str(po_child_group[key]["price"]))
                set_sub_element(article, 'priceList', '16' if tier_label == 'regular' else '110')
                set_sub_element(article, 'Uom', 'PCS')

            set_sub_element(footer, 'poCost', str(round(document_total, 2)))

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        await _otmf_commit(db_session)
        tracking_started = False
        return ("Success", f"Converted file saved:\n{output_file}", xml_content)

    except Exception as e:
        if tracking_started:
            try:
                await _otmf_rollback(db_session)
            except Exception:
                traceback.print_exc()
        traceback.print_exc()
        return failed_conversion_message(e)

def get_price_tier(sku, excel_price):
    price_data = SHOPEE_PRICE.get(sku)

    if not price_data:
        return None

    try:
        excel_price = Decimal(str(excel_price))
    except (InvalidOperation, TypeError, ValueError):
        return None

    for tier in ("regular", "special"):
        configured_price = price_data.get(tier)

        if configured_price is not None:
            if excel_price == Decimal(str(configured_price)):
                return tier

    return None

def build_price_tiers(rows, product_map, name_field = 'itemName', price_field = 'unitPrice'):
    prices = {}

    for row in rows:
        name = get_name(row, name_field)
        price = float(get_name(row, price_field) or 0)
        prices.setdefault(name, set()).add(price)

    tiers = {}
    for sku, prices in prices.items():
        tiers[sku] = {
            "regular": max(prices),
            "special": min(prices)
        }
    return tiers

def classify_price(sku, price, tiers):
    tier = tiers.get(sku)
    if not tier or tier["regular"] == tier["special"]:
        return "regular"

    if price <= tier["special"]:
        return "special"
    elif price >= tier["regular"]:
        return "regular"
    else:
        return "special" if abs(price - tier["special"]) <= abs(price - tier["regular"]) else "regular"

async def shopee_to_xml(selected_file, db_session=None, current_user=None):
    """Convert Shopee Excel and assign OTMF numbers inside this function."""
    if db_session is None:
        return (
            "Error",
            "OTMF tracking requires a SQLAlchemy database session. "
            "Pass db_session from your FastAPI endpoint.",
            None,
        )

    tracking_started = False
    try:
        from sqlalchemy import select, update

        OTMFCounter, OTMFTransaction, OTMFTransactionHistory = _get_otmf_models()
        batch_id = _otmf_uuid.uuid4()
        created_by = _otmf_user_name(current_user)
        seen_sources = set()

        po_groups = {}
        file = await get_excel_file(selected_file)
        file.columns = (
            file.columns
            .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
        )
        xmlFile = file.to_xml(index=False)
        parsedFile = ET.fromstring(xmlFile)
        all_rows = parsedFile.findall('row')
        price_tiers = build_price_tiers(all_rows, PRODUCTS, "ProductName", "OriginalPrice")

        for row in parsedFile.findall('row'):
            key = (
                get_name(row, 'OrderID'),
                'C23-01822',
                'SH - ABCD 2',
                get_name(row, 'OrderCreationDate'),
                get_name(row, 'UsernameBuyer'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        documents_by_number = {}
        for (document_no, customer_code, customer_name, date_created, username), rows in po_groups.items():
            if document_no not in documents_by_number:
                documents_by_number[document_no] = {
                    'customer_code': customer_code,
                    'customer_name': customer_name,
                    'date_created': date_created,
                    'username': username,
                    'rows': []
                }
            documents_by_number[document_no]['rows'].extend(rows)

        xml_root = ET.Element('xml')

        for document_no, doc_data in documents_by_number.items():
            rows = doc_data['rows']
            customer_code = doc_data['customer_code']
            customer_name = doc_data['customer_name']
            date_created = doc_data['date_created']
            username = doc_data['username']
            source_order_no = str(document_no or '').strip()
            card_code = str(customer_code or '').strip()
            if not source_order_no:
                raise ValueError("A Shopee document is missing its OrderID.")

            source_key = ("shopee", source_order_no, card_code)
            if source_key in seen_sources:
                raise ValueError(f"Duplicate Shopee source order in file: {source_order_no}")
            seen_sources.add(source_key)

            tracking_started = True
            existing_stmt = (
                select(OTMFTransaction)
                .where(
                    OTMFTransaction.platform == "shopee",
                    OTMFTransaction.source_order_no == source_order_no,
                    OTMFTransaction.card_code == card_code,
                )
                .with_hint(
                    OTMFTransaction.__table__,
                    "WITH (UPDLOCK, HOLDLOCK)",
                    dialect_name="mssql",
                )
            )
            existing_result = await _otmf_execute(db_session, existing_stmt)
            existing = existing_result.scalar_one_or_none()

            if existing is not None:
                otmf_no = int(existing.otmf_no)
                if existing.status == "UPLOADED_TO_SAP":
                    raise ValueError(
                        f"Shopee order {source_order_no} was already uploaded to SAP "
                        f"under OTMF {otmf_no}; duplicate upload was blocked."
                    )
                transaction_id = existing.id
                history_status = existing.status
                history_remarks = (
                    f"Existing Shopee transaction reused. File: "
                    f"{selected_file.filename}; batch: {batch_id}."
                )
            else:
                counter_result = await _otmf_execute(
                    db_session,
                    update(OTMFCounter)
                    .where(OTMFCounter.counter_key == OTMF_COUNTER_KEY)
                    .values(last_number=OTMFCounter.last_number + 1),
                )
                if counter_result.rowcount != 1:
                    raise RuntimeError(
                        f"OTMF counter '{OTMF_COUNTER_KEY}' is missing or not initialized."
                    )
                number_result = await _otmf_execute(
                    db_session,
                    select(OTMFCounter.last_number).where(
                        OTMFCounter.counter_key == OTMF_COUNTER_KEY
                    ),
                )
                otmf_no = int(number_result.scalar_one())

                transaction = OTMFTransaction(
                    otmf_no=otmf_no,
                    batch_id=batch_id,
                    platform="shopee",
                    source_order_no=source_order_no,
                    card_code=card_code,
                    customer_name=str(customer_name or '')[:200] or None,
                    original_file_name=str(selected_file.filename or '')[:260] or None,
                    status="CONVERTED",
                    created_by=created_by,
                )
                db_session.add(transaction)
                await _otmf_flush(db_session)
                transaction_id = transaction.id
                history_status = "CONVERTED"
                history_remarks = (
                    f"OTMF {otmf_no} assigned during Shopee conversion. "
                    f"Source order: {source_order_no}; batch: {batch_id}."
                )

            db_session.add(
                OTMFTransactionHistory(
                    transaction_id=transaction_id,
                    status=history_status,
                    remarks=history_remarks[:1000],
                    created_by=created_by,
                )
            )

            document = ET.SubElement(xml_root, 'document')
            header = ET.SubElement(document, 'header')
            # SAP documentNumber receives OTMF; source OrderID is retained in DB/Remarks.
            set_sub_element(header, 'documentNumber', otmf_no)
            set_sub_element(header, 'cardcode', card_code)
            set_sub_element(header, 'CompanyName', customer_name)
            set_sub_element(header, 'ecommerce_sold_to', username)

            dt = transformDateTime3(date_created)
            set_sub_element(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            set_sub_element(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))

            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            set_sub_element(importantNotification, 'Remarks', 'Shopee - ' + source_order_no)

            body = ET.SubElement(document, 'body')
            total_pocost = 0

            for row in rows:
                name = get_name(row, 'ProductName')
                sku = PRODUCTS.get(name, "UNKNOWN")
                unit_price = float(get_name(row, 'OriginalPrice') or 0)
                price_data = SHOPEE_PRICE.get(sku)
                tier_label = None
                if isinstance(price_data, dict):
                    tier_label = price_data.get(unit_price)

                qty = float(get_name(row, 'Quantity') or 0)
                article = ET.SubElement(body, 'article')
                set_sub_element(
                    article,
                    'sku',
                    PRODUCTS.get(get_name(row, 'ProductName'), 'UNKNOWN PRODUCT')
                )
                set_sub_element(article, 'skuDescription', get_name(row, 'ProductName'))
                set_sub_element(article, 'buyQuantity', str(qty))
                set_sub_element(article, 'buyCost', str(unit_price))
                set_sub_element(article, 'Uom', 'PCS')
                set_sub_element(article, 'priceList', '16' if tier_label == 'regular' else '110')
                set_sub_element(article, 'LessVoucher', str(get_name(row, 'ShopeeVoucherPHP')))
                total_pocost += qty * unit_price

            set_sub_element(footer, 'poCost', str(round(total_pocost, 2)))

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        await _otmf_commit(db_session)
        tracking_started = False
        return ("Success", f"Converted file saved:\n{output_file}", xml_content)

    except Exception as e:
        if tracking_started:
            try:
                await _otmf_rollback(db_session)
            except Exception:
                traceback.print_exc()
        traceback.print_exc()
        return failed_conversion_message(e)

def elem_to_dict(elem):
    data = {}
    for child in elem:
        tag = child.tag.split('}')[-1]
        if len(child):
            data[tag] = elem_to_dict(child)
        else:
            data[tag] = child.text.strip() if child.text else ""
    return data


def dict_to_xml(parent, data):
    if isinstance(data, dict):
        for key, value in data.items():
            elem = ET.SubElement(parent, key)
            dict_to_xml(elem, value)

    elif isinstance(data, list):
        for item in data:
            item_elem = ET.SubElement(parent, "item")
            dict_to_xml(item_elem, item)

    else:
        parent.text = str(data)


async def suy_sing_to_xml(zip_file):
    try:
        content = await zip_file.read()
        zip_bytes = BytesIO(content)

        root = ET.Element("documents")
        docs = {}

        with ZipFile(zip_bytes) as z:
            for filename in z.namelist():
                if not filename.endswith(".xml"):
                    continue

                rootElem = ET.fromstring(z.read(filename))

                headers = {}
                body = []

                # -------- HEADER --------
                for elem in rootElem:
                    tag_name = elem.tag.split('}')[-1]

                    if tag_name == 'lineItems':
                        continue

                    if len(elem):
                        headers[tag_name] = elem_to_dict(elem)
                    else:
                        headers[tag_name] = elem.text.strip() if elem.text else ""

                tagName = headers.get("site", {}).get("sitename", "")
                docNum = headers.get("docnum", "")
                cancelDate = headers.get("candate", '')

                headers["comments"] = f"PO# {docNum} - SUY SING {tagName} \n CANCEL DATE: {cancelDate}"
                headers["sitecode"] = SUY_SING_STORES.get('cardcode', 'UNKNOWN')
                headers["sitename"] = SUY_SING_STORES.get('cardname', 'UNKNOWN')
                headers["ship_to_code"] = SUY_SING_STORES.get(tagName, 'UNKNOWN')

                total_pocost = 0
                for lineItem in rootElem.findall('.//{*}lineItems'):
                    item = {}
                    for child in lineItem:
                        tag_name = child.tag.split('}')[-1]
                        item[tag_name] = child.text.strip() if child.text else ""

                    qty = float(item.get("quantity", 0))
                    price = float(item.get("price", 0))
                    total_pocost += qty * price

                    itemnum = item.get("itemnumber")
                    if itemnum and itemnum in SUY_SING_PRICE:
                        product = SUY_SING_PRICE[itemnum]
                        item["itemnumber"] = product["platform_item_code"]
                        item["description"] = product["platform_item_name"]
                        item["price"] = product["unit_price"]
                        item["discount_1"] = product["regular_discount"]
                        item["discount_remarks"] = product["regular_discount_remarks"]
                        item["discount_2"] = product["regular_discount_2"]
                        item["discount_remarks_2"] = product["regular_discount_remarks_2"]
                        item["uom"] = 'PCS'

                    body.append(item)

                # -------- STORE PO COST IN HEADER --------
                headers["pocost"] = total_pocost

                # -------- STORE DOCUMENT --------
                docnum = headers.get("docnum")
                if docnum:
                    docs[docnum] = {
                        "headers": headers,
                        "body": body
                    }

        for docnum, data in docs.items():
            document = ET.SubElement(root, "document")

            header_elem = ET.SubElement(document, "header")
            dict_to_xml(header_elem, data["headers"])

            body_elem = ET.SubElement(document, "body")
            for item in data["body"]:
                article = ET.SubElement(body_elem, "article")
                dict_to_xml(article, item)

        return success_response(zip_file, root)

    except Exception as e:
        return failed_conversion_message(e)


async def ever_xml(selected_file):
    try:

        file = await get_excel_file(selected_file, [0, 1, 2, 4, 5, 7])
        file.columns = file.columns.str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
        file.columns = ["Site", "Location", "PurchDoc", "ToBeInv", "Rel", "Article",
                        "Shorttext", "Quantity", "Netprice", "Tobedel", "Tobedel", "BUn", "Tobeinv1", "S"]

        xmlFile = file.to_xml()
        parsedFile = ET.fromstring(xmlFile)

        po_groups = {}
        date = ''

        for row in parsedFile.findall('row'):
            idx = ''
            if get_name(row, 'index') == '0':
                date = get_name(row, 'Site')
                continue

            else:
                idx = get_name(row, 'PurchDoc')
                if not idx or str(idx).strip() == "":
                    continue

                Location = get_name(row, 'Location')
                CompanyName = ""
                cardcode = ""

                loc_norm = normalize(Location)

                for key, value in EVER_PLUS_STORES.items():
                    branch = normalize(value.split('-')[-1])

                    if branch in loc_norm or loc_norm in branch:
                        CompanyName = value
                        cardcode = key
                        break

                key = (
                    idx,
                    date,
                    cardcode,
                    CompanyName,
                    get_name(row, 'PurchDoc'),
                    get_name(row, 'Location'),
                    get_name(row, 'ToBeInv')
                )

                if key not in po_groups:
                    po_groups[key] = []
                po_groups[key].append(row)

        documents_by_number = {}
        for (Site, DocDate, cardcode, CompanyName, PurchDoc, Location, ToBeInv), rows in po_groups.items():
            if PurchDoc == None:
                poCost = ToBeInv
                continue
            doc_key = PurchDoc

            if doc_key not in documents_by_number:
                documents_by_number[doc_key] = {
                    'Site': Site,
                    'DocDate': DocDate,
                    'cardcode': cardcode,
                    'CompanyName': CompanyName,
                    'PurchDoc': PurchDoc,
                    'Location': Location,
                    'ToBeInv': ToBeInv,
                    'poCost': 0.0,
                    'rows': []
                }
            documents_by_number[doc_key]['rows'].extend(rows)

        xml_root = ET.Element('xml')

        # Process grouped documents
        for doc_key, doc_data in documents_by_number.items():
            Site = doc_data['Site']
            DocDate = doc_data['DocDate']
            cardcode = doc_data['cardcode']
            CompanyName = doc_data['CompanyName']
            PurchDoc = doc_data['PurchDoc']
            Location = doc_data['Location']
            ToBeInv = doc_data['ToBeInv']
            rows = doc_data['rows']

            calculated_po_cost = 0.0
            for row in rows:
                netprice = get_name(row, 'Netprice')
                if netprice:
                    calculated_po_cost += float(netprice)

            document = ET.SubElement(xml_root, 'document')

            header = ET.SubElement(document, 'header')
            set_sub_element(header, 'documentNumber',
                            Site)
            set_sub_element(header, 'cardcode', cardcode)
            set_sub_element(header, 'CompanyName', CompanyName)
            dt = transformDateTime4(DocDate)
            set_sub_element(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            set_sub_element(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))

            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            set_sub_element(importantNotification, 'Remarks', 'Ever - ' + str(Site))

            new_po_cost = 0
            discount = 0
            body = ET.SubElement(document, 'body')
            for row in rows:
                article = ET.SubElement(body, 'article')
                sku = get_name(row, 'Article')
                item_warehouse = ""

                for key, value in EVER_ITEMS.items():
                    if sku in key:
                        orig_cost = (to_float(value.get('unit_price', '0')) * to_float(get_name(row, 'Quantity')))
                        discount = orig_cost * to_float(value.get('regular_discount', '0'))
                        new_po_cost += orig_cost
                        set_sub_element(article, 'sku', value.get('platform_item_code', ''))
                        set_sub_element(article, 'skuDescription', value.get('platform_item_name', ''))
                        set_sub_element(article, 'buyQuantity', get_name(row, 'Quantity'))
                        set_sub_element(article, 'buyCost', value.get('unit_price', '0'))
                        set_sub_element(article, 'discountRemarks', value.get('regular_discount_remarks', ''))
                        item_warehouse = "TPF-GLM" if str(value.get('platform_item_name', '')).upper().startswith(
                            "MILKITA") else ""
                        break

                set_sub_element(article, 'Uom', 'PCS')
                set_sub_element(article, 'discount', discount)
                set_sub_element(article, 'Warehouse', item_warehouse)

            set_sub_element(footer, 'poCost', str(new_po_cost))

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)

def set_sub_element(parent, tag, text):
    """Helper to create sub-elements cleanly"""
    elem = ET.SubElement(parent, tag)
    elem.text = str(text) if text is not None else ""


def set_sub_element(parent, tag, text):
    """Helper to create sub-elements cleanly"""
    elem = ET.SubElement(parent, tag)
    elem.text = str(text) if text is not None else ""


def parse_description(text):
    pattern = r":([^:]+):([^:]+)"
    return {k.strip(): v.strip() for k, v in re.findall(pattern, text)}


async def puregold_v1_xml(selected_file):
    content = await selected_file.read()
    zip_bytes = BytesIO(content)
    xml_root = ET.Element("xml")

    try:
        with ZipFile(zip_bytes) as z:
            for filename in z.namelist():
                if not filename.lower().endswith(".xml"):
                    continue

                raw_xml = z.read(filename)
                root = ET.fromstring(raw_xml)

                po_number = root.attrib.get("documentId", "")
                creationDate = root.attrib.get("creationDate", "")
                delivery_date = root.findtext(".//{*}deliveryDate/{*}from/{*}date", default="")

                document = ET.SubElement(xml_root, 'document')

                # ========= HEADER =========
                header = ET.SubElement(document, 'header')

                notes = root.findtext(".//{*}notes", default="")
                notes = parse_description(notes)

                sku_name = ''
                sku_code = ''
                curr_gln = root.findtext("orderLogisticalInformation/shipToLogistics/shipTo/gln")
                curr_gln = curr_gln.text if curr_gln is not None else ""

                if curr_gln in ['4806517270105', 'CROSSDOCK NORTH - AYG']:
                    sku_name = 'AYAGOLD RETAILERS INC.'
                    sku_code = 'C24-02245'
                elif curr_gln in ['4806517270112']:
                    sku_name = 'PPCI SUBIC INC.'
                    sku_code = 'C24-02244'
                else:
                    sku_name = 'PUREGOLD PRICE CLUB INC.'
                    sku_code = 'C20-00468'

                ET.SubElement(header, 'cardcode').text = sku_code
                ET.SubElement(header, 'cardname').text = sku_name
                ET.SubElement(header, 'poNumber').text = po_number
                ET.SubElement(header, 'dateEntry').text = creationDate
                ET.SubElement(header, 'dateReceipt').text = delivery_date

                # ========= FOOTER =========
                footer = ET.SubElement(document, 'footer')
                importantNotification = ET.SubElement(footer, 'ImportantNotification')

                set_sub_element(
                    importantNotification,
                    'Remarks',
                    'Puregold V1 - ' + po_number + ', ' + notes.get('dlvLocation', '') + ', ' + notes.get('dlvAddress',
                                                                                                          '')
                )

                # ========= BODY =========
                items = []
                body = ET.SubElement(document, 'body')
                for node in root.iter():
                    if node.find("{*}itemId") is not None or node.find("{*}requestedQuantity") is not None:
                        items.append(node)

                total = Decimal("0")

                for item in items:
                    article = ET.SubElement(body, 'article')

                    line_no = item.get("lineItemNumber", "")
                    sku = item.findtext("{*}itemId/{*}gtin", "") or item.findtext("{*}gtin", "")

                    sku_description = item.findtext("{*}description", "")
                    sku_description = parse_description(sku_description)

                    rq = item.find("{*}requestedQuantity")
                    qty = rq.get("ordered") if rq is not None else ""

                    for key, value in PUREGOLD_ITEMS.items():
                        if sku_description['description'] in key:
                            total += Decimal(value.get('unit_price', '').replace(',', '')) * Decimal(
                                qty.replace(',', ''))
                            set_sub_element(article, 'lineNumber', line_no)
                            set_sub_element(article, 'sku', value.get('platform_item_code', ''))
                            set_sub_element(article, 'description', value.get('platform_item_name', ''))
                            set_sub_element(article, 'qty', qty)
                            set_sub_element(article, 'buyCost', value.get('unit_price', ''))
                            set_sub_element(article, 'discount', value.get('regular_discount_remarks', ''))
                            set_sub_element(article, 'buyUM', sku_description.get('buyUM', ''))
                            break

                ET.SubElement(footer, 'poCost').text = str(total)

        return success_response(selected_file, xml_root)

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)


async def puregold_v4_xml(selected_file):
    content = await selected_file.read()
    zip_bytes = BytesIO(content)

    xml_root = ET.Element("xml")

    try:
        with ZipFile(zip_bytes) as z:
            for filename in z.namelist():
                if not filename.lower().endswith(".xml"):
                    continue

                raw_xml = z.read(filename)
                root = ET.fromstring(raw_xml)

                document = ET.SubElement(xml_root, 'document')

                header = ET.SubElement(document, 'header')

                po_number = root.findtext("orderId", "")

                document_date = root.attrib.get("creationDateTime", "")
                document_date = transformDateTimeISO(document_date)

                desc_node = root.find("orderLogisticalInformation/shipToLogistics/ultimateConsignee/nameAndAddress")
                desc_text = desc_node.text if desc_node is not None else ""
                desc = parse_description(desc_text)

                delivery_node = root.find(
                    "orderLogisticalInformation/orderLogisticalDateGroup/requestedDeliveryDateAtUltimateConsignee/earliestDate")

                if delivery_node is None:
                    delivery_node = root.find(
                        "orderLogisticalInformation/orderLogisticalDateGroup/requestedDeliveryDate/earliestDate")

                delivery_date = delivery_node.text if delivery_node is not None else ""
                delivery_date = transformDateTimeISO(delivery_date)

                cancelled_date = root.findtext("orderLogisticalInformation/cancelIfNotDeliveredByDateTime", "")
                cancelled_date = transformDateTimeISO(cancelled_date)

                sku_name = ''
                sku_code = ''
                curr_gln = root.findtext("orderPartyInformation/contentOwner/gln")
                curr_gln = curr_gln if curr_gln is not None else ''

                #For World brand
                wbl_gln = root.findtext("orderPartyInformation/seller/gln")
                wbl_gln = wbl_gln if wbl_gln is not None else ''

                # I've added logic for wbl where it maps the customer
                if wbl_gln in '4807999015383':
                    if curr_gln in '4806517278804':
                        sku_code = 'W26-00024'
                        sku_name = 'PUREGOLD PRICE CLUB, INC.'
                    elif curr_gln in '4806517270112':
                        sku_code = 'W26-00025'
                        sku_name = 'PPCI SUBIC INC.'
                    else:
                        sku_code = 'W26-00026'
                        sku_name = 'AYAGOLD RETAILERS INC.'
                else:
                    if curr_gln in ['4806517270105', 'CROSSDOCK NORTH - AYG']:
                        sku_name = 'AYAGOLD RETAILERS INC.'
                        sku_code = 'C24-02245'
                    elif curr_gln in ['4806517270112']:
                        sku_name = 'PPCI SUBIC INC.'
                        sku_code = 'C24-02244'
                    else:
                        sku_name = 'PUREGOLD PRICE CLUB INC.'
                        sku_code = 'C20-00468'

                ET.SubElement(header, 'cardcode').text = sku_code
                ET.SubElement(header, 'cardname').text = sku_name
                ET.SubElement(header, 'poNumber').text = po_number
                ET.SubElement(header, 'dateEntry').text = document_date
                ET.SubElement(header, 'dateDelivery').text = delivery_date
                ET.SubElement(header, 'dateCancel').text = cancelled_date

                footer = ET.SubElement(document, 'footer')
                importantNotification = ET.SubElement(footer, 'ImportantNotification')
                remarks_str = (
                    'PO# ' + po_number + ' - ' +
                    'PUREGOLD V4 - ' + desc.get('dlvLocation', '') +
                    ' \n' + 'CANCEL DATE: ' + cancelled_date
                )
                set_sub_element(importantNotification, 'Remarks', remarks_str)

                body = ET.SubElement(document, 'body')

                total_po_cost = Decimal("0.00")

                for item in root.iter():
                    if not item.tag.endswith("orderLineItem"):
                        continue

                    full_sku_id = item.findtext("{*}tradeItemId/{*}additionalTradeItemId/{*}value", "")
                    base_sku_id = full_sku_id.split('-')[0] if '-' in full_sku_id else full_sku_id

                    rq = item.find("{*}requestedQuantity")
                    qty = rq.findtext("{*}value", "0") if rq is not None else "0"
                    uom = rq.attrib.get("unitOfMeasure", "") if rq is not None else ""

                    # Guard against unknown SKUs
                    product_data = PUREGOLD_ITEMS.get(base_sku_id)
                    if product_data is None:
                        continue

                    # Compute poCost from YOUR prices x qty, not the PO's netPrice
                    unit_price = Decimal(product_data.get('unit_price', '0').replace(',', ''))
                    qty_decimal = Decimal(qty)
                    total_po_cost += unit_price * qty_decimal

                    article = ET.SubElement(body, 'article')
                    line_number = item.attrib.get('number', '')
                    set_sub_element(article, 'lineNumber', line_number)
                    set_sub_element(article, 'sku', product_data.get('platform_item_code', ''))
                    set_sub_element(article, 'description', product_data.get('platform_item_name', ''))
                    set_sub_element(article, 'qty', f"{qty.rstrip('0').rstrip('.')}")
                    set_sub_element(article, 'discount', product_data.get('regular_discount_remarks', ''))
                    set_sub_element(article, 'buyUM', uom)
                    set_sub_element(article, 'buyCost', product_data.get('unit_price', '').replace(',', ''))

                ET.SubElement(footer, 'poCost').text = str(total_po_cost)

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)

def set_text(parent, tag, value):
    element = ET.SubElement(parent, tag)
    element.text = str(value) if value is not None else ""


async def ultramega_xml(selected_file):
    content = await selected_file.read()
    zip_bytes = BytesIO(content)

    master_root = ET.Element("documents")
    no_mapping = set()
    try:
        with ZipFile(zip_bytes) as z:
            for filename in z.namelist():
                if not filename.endswith(".xml"):
                    continue

                try:
                    file_content = z.read(filename)
                    xml_data = ET.fromstring(file_content)
                except ET.ParseError:
                    continue

                try:
                    document = ET.SubElement(master_root, "document")
                    header = ET.SubElement(document, "header")

                    po_number = xml_data.findtext("orderId", "N/A")
                    delivery_date = xml_data.attrib.get("orderDate", "N/A")

                    cancel_date = xml_data.find(
                        "orderLogisticalInformation/cancelIfNotDeliveredByDate/dateAndTime/date"
                    )
                    cancel_date = cancel_date.text if cancel_date is not None else "N/A"

                    ship_to = xml_data.find(
                        "orderLogisticalInformation/shipToLogistics/shipTo/name"
                    )
                    ship_to = ship_to.text if ship_to is not None else "N/A"

                    card_code = ""
                    card_name = ""
                    ship_to_code = ''

                    store = ULTRAMEGA_STORES.get(ship_to, {})
                    if store:
                        card_code = store.get("CardCode", "Unkwown")
                        card_name = store.get("CardName", "Unknown")
                        ship_to_code = store.get("ShipToCode", "Unkwown")
                    else:
                        no_mapping.add(filename + ' ' + po_number + ' ' + ship_to + ' ')

                    set_text(header, "poNumber", po_number)
                    set_text(header, "cardcode", card_code)
                    set_text(header, "cardname", card_name)
                    set_text(header, "dateEntry", delivery_date)
                    set_text(header, "dateReceipt", delivery_date)
                    set_text(header, "cancelDate", cancel_date)
                    set_text(header, 'shipToCode', ship_to_code)

                    body = ET.SubElement(document, "body")
                    total_cost = Decimal("0")
                    for item in xml_data.iter():
                        rq = item.find("{*}requestedQuantity")
                        if rq is None:
                            continue

                        sku = item.findtext("{*}tradeItemId/{*}gtin", "")
                        if sku not in ULTRAMEGA_ITEMS:
                            continue
                        # if sku == "19557727929247":
                        #     continue

                        article = ET.SubElement(body, "article")

                        line_num = item.attrib.get("number", "")
                        desc = item.findtext("{*}description", "")
                        qty = rq.findtext("{*}value", "0")
                        uom = rq.attrib.get("unitOfMeasure", "PCS")
                        price_elem = item.find("{*}netPrice/{*}monetaryAmount")

                        for key, value in ULTRAMEGA_ITEMS.items():
                            if sku in key:
                                price = Decimal(value.get('unit_price', '0').replace(",", ""))
                                total_cost += price * Decimal(qty.replace(',', ''))
                                set_text(article, "lineNumber", line_num)
                                set_text(article, "sku", value.get('platform_item_code', ''))
                                set_text(article, "description", value.get('platform_item_name', ''))
                                set_text(article, "qty", qty)
                                set_text(article, "buyUM", uom)
                                set_text(article, "buyCost", value.get('unit_price', ''))
                                set_text(article, "discount", value.get('regular_discount', ''))
                                set_text(article, "discountRemarks", value.get('regular_discount_remarks', ''))
                                break

                    footer = ET.SubElement(document, "footer")
                    imp = ET.SubElement(footer, "ImportantNotification")
                    # f"PO# {poNumber} SM - {cardname} \n CANCEL DATE: {dateCancel}"
                    set_text(imp, "Remarks", f"PO# {po_number} - Ultra Mega \n CANCEL DATE: {cancel_date}")
                    set_text(footer, "poCost", f"{total_cost:.2f}")

                except Exception:
                    traceback.print_exc()
                    continue

        pprint.pprint(no_mapping)
        return success_response(selected_file, master_root)
    except Exception as e:
        return failed_conversion_message(e)

def get_definition(curr_def_str: str) -> str:
    definitions = {
        'AXIS': 'PASIG',
        'North DC Malolos': 'MALOLOS'
    }
    return definitions.get(curr_def_str, curr_def_str)

async def super8_xml(selected_file):
    try:
        # ========= READ UPLOADED FILE =========
        content = await selected_file.read()

        csv_files = []

        if zipfile.is_zipfile(BytesIO(content)):
            with zipfile.ZipFile(BytesIO(content)) as z:
                for name in z.namelist():
                    if name.lower().endswith(".csv"):
                        csv_content = z.read(name)
                        csv_files.append(StringIO(csv_content.decode("utf-8", errors="ignore"), newline=""))
        else:
            # SINGLE CSV
            csv_files.append(StringIO(content.decode("utf-8", errors="ignore"), newline=""))

        if not csv_files:
            raise ValueError("No CSV file found")

        # ========= SINGLE XML ROOT =========
        xml_root = ET.Element("xml")

        # ========= PROCESS EACH CSV =========

        for csv_file in csv_files:
            header_csv = {}

            # HEADER PARSING
            csv_file.seek(0)
            reader = csv.reader(csv_file)

            for row in reader:
                if row and row[0].strip().replace('"', '') == "Quantity":
                    break

                if len(row) < 2:
                    continue

                for i in range(0, len(row), 2):
                    key = row[i].strip().replace('"', '')
                    value = row[i + 1].strip().replace('"', '') if i + 1 < len(row) else ""

                    if key == "Destination Name" and value:
                        header_csv["cardcode"] = SUPER_8.get('CardCode', 'n/a')
                        header_csv["cardname"] = SUPER_8.get('CardName', 'n/a')
                        header_csv["address"] = SUPER_8.get('Addresses', {}).get(get_definition(value), {}).get('Address', 'n/a')
                        header_csv["key_map"] = value
                        break

                    header_csv[key] = value
            # SAFE HEADER ACCESS
            po_no = header_csv.get("PO No.", "")
            cardcode = header_csv.get("cardcode", "")
            cardname = header_csv.get("cardname", "")
            address = header_csv.get("address", "")
            key_map = header_csv.get("key_map", "")

            try:
                document_date = datetime.strptime(header_csv.get("PO Date", ""), "%Y%m%d").date()
            except Exception:
                document_date = ""
            try:
                delivery_date = datetime.strptime(header_csv.get("Delivery Date", ""), "%Y%m%d").date()
            except Exception:
                delivery_date = ""
            try:
                cancelled_date = datetime.strptime(header_csv.get('Last Delivery Date'), "%Y%m%d").strftime("%m/%d/%Y")
            except Exception:
                cancelled_date = ''

            # ========= DOCUMENT NODE =========
            document = ET.SubElement(xml_root, "document")

            header = ET.SubElement(document, "header")

            ET.SubElement(header, "poNumber").text = po_no
            ET.SubElement(header, "cardcode").text = cardcode
            ET.SubElement(header, "cardname").text = cardname
            ET.SubElement(header, "dateReceipt").text = str(document_date)
            ET.SubElement(header, "dateDelivery").text = str(delivery_date)
            ET.SubElement(header, "address").text = address


            # FOOTER
            footer = ET.SubElement(document, "footer")
            imp = ET.SubElement(footer, "ImportantNotification")

            def s(val):
                return "" if val is None else str(val)

            ET.SubElement(imp, 'Remarks').text = (
                    f'PO# ' + s(header_csv.get('PO No.')) + " - " + s(header_csv.get('Sender')) + " " + key_map + ' \n' +
                    f'CANCEL DATE: ' + str(cancelled_date)
            )
            idx = 0

            # BODY
            csv_file.seek(0)
            reader = csv.reader(csv_file)
            header_row_index = 0
            for i, row in enumerate(reader):
                if row and row[0].strip().replace('"', '') == "Quantity":
                    header_row_index = i
                    break

            csv_file.seek(0)
            df = pd.read_csv(csv_file, skiprows=header_row_index, on_bad_lines="skip")

            body = ET.SubElement(document, "body")
            poCost = Decimal("0")
            for _, row in df.iterrows():
                idx = int(idx) + 1
                sku_description = str(row.get("Item Desciption", "")).strip()
                matched = next(
                    (value for key, value in SUPER8_ITEMS.items() if key in sku_description),
                    None,
                )

                if matched is None:
                    print(f"No SUPER8_ITEMS match for: {sku_description!r}")
                    idx -= 1
                    continue


                article = ET.SubElement(body, "article")

                qty = row.get("Quantity", 0)
                price_raw = str(row.get("List Price", "0")).replace(",", "")

                try:
                    price = Decimal(price_raw)
                except:
                    price = Decimal("0")
                unit = str(row.get("Unit", "")).lower()
                sel_um = "PCS" if unit == "cs" else unit.upper()

                for key, value in SUPER8_ITEMS.items():
                    if key in sku_description:
                        set_text(article, "lineNumber", idx)
                        set_text(article, "SKU", value.get('platform_item_code', ''))
                        set_text(article, "skuDescription", value.get('platform_item_name', ''))
                        set_text(article, "buyQuantity", qty)
                        set_text(article, "selUm", sel_um)
                        set_text(article, "buyCost", value.get('unit_price', ''))
                        set_text(article, "discount", value.get('regular_discount', ''))
                        set_text(article, "discountRemarks", value.get('regular_discount_remarks', ''))
                        break

                poCost += price * Decimal(str(qty))

            ET.SubElement(footer, "poCost").text = f"{poCost:.2f}"

        print(f"CSV descriptions found: {df['Item Desciption'].tolist()}")
        print(f"SUPER8_ITEMS keys: {list(SUPER8_ITEMS.keys())}")
        # RETURN SINGLE XML ROOT containing all documents
        return success_response(selected_file, xml_root)

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)


async def alfamart_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        po_groups = {}

        for row in root.findall('row'):
            key = (
                get_name(row, 'PONumber'),
                get_name(row, 'CompanyName'),
                get_name(row, 'DateEntry'),
                get_name(row, 'DateReceipt'),
                get_name(row, 'ImportantRemarks'),
            )

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (poNumber, company, dateEntry, dateReceipt, note1), rows in po_groups.items():
            # Document node
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'company').text = company
            ET.SubElement(header, 'dateEntry').text = dateEntry
            ET.SubElement(header, 'dateReceipt').text = dateReceipt
            total_amount = sum(float(get_name(r, 'TotalAmount')) for r in rows)
            ET.SubElement(header, 'poCost').text = f"{total_amount:.2f}"

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification, 'Remarks').text = 'Alfamart - ' + poNumber

            # Body
            body = ET.SubElement(document, 'body')

            for row in rows:
                article = ET.SubElement(body, 'article')
                ET.SubElement(article, 'SKU').text = get_name(row, 'SKUMatCode')
                ET.SubElement(article, 'skuDescription').text = get_name(row, 'Description')
                ET.SubElement(article, 'buyQuantity').text = get_name(row, 'BuyQty')
                ET.SubElement(article, 'buyCost').text = get_name(row, 'BuyCost')
                ET.SubElement(article, 'selUm').text = get_name(row, 'BuyUM')

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"Converted file saved:\n{output_file}", xml_content)
    except Exception as e:
        return failed_conversion_message(e)


async def alfamart_v2_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        po_groups = {}

        for row in root.findall('row'):
            key = (
                get_name(row, 'PONumber'),
                get_name(row, 'CompanyName'),
                get_name(row, 'DateEntry'),
                get_name(row, 'DateReceipt'),
                get_name(row, 'ImportantRemarks'),
                get_name(row, 'SiteCode'),
                get_name(row, 'SiteName'),
                get_name(row, 'DateCancel')
            )

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (poNumber, company, dateEntry, dateReceipt, note1, site_code, site_name,
             cancel_date), rows in po_groups.items():
            # Document node
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'company').text = company
            ET.SubElement(header, 'sitecode').text = 'C20-00534'
            ET.SubElement(header, 'sitename').text = 'ALFAMART TRADING PHILIPPINES, INC.'
            ET.SubElement(header, 'dateEntry').text = dateEntry
            ET.SubElement(header, 'dateReceipt').text = dateReceipt

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification,
                          'Remarks').text = f"PO# {poNumber} - Alfamart \n CANCEL DATE: {cancel_date}"

            # Body
            body = ET.SubElement(document, 'body')
            total_amount = 0

            for row in rows:
                article = ET.SubElement(body, 'article')

                sku_at_adre = get_name(row, 'SKUMatCode')

                sku = next(
                    (
                        value for value in ALFAMART_PRICE.values()
                        if value.get('sku_at_adre') == sku_at_adre
                    ),
                    None
                )

                sku = sku or {}
                total_amount += (
                        float(sku.get('unit_price', 0))
                        * float(get_name(row, 'BuyQty'))
                )

                ET.SubElement(article, 'SKU').text = sku.get('platform_item_code')
                ET.SubElement(article, 'skuDescription').text = sku.get('platform_item_name')
                ET.SubElement(article, 'buyQuantity').text = get_name(row, 'BuyQty')
                ET.SubElement(article, 'buyCost').text = sku.get('unit_price')
                ET.SubElement(article, 'selUm').text = get_name(row, 'BuyUM')
                ET.SubElement(article, 'ugpentry').text = (
                    '3' if get_name(row, 'BuyUM') == 'PCS' else '8'
                )
                ET.SubElement(article, 'itemRemarks1').text = sku.get('regular_discount_remarks')

            ET.SubElement(header, 'poCost').text = f"{total_amount:.2f}"

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"Converted file saved:\n{output_file}", xml_content)
    except Exception as e:
        return failed_conversion_message(e)

import unicodedata
SM_STORE_ALIASES = {
    "SMCo THE PARKWAY GENERAL TRIAS CAVI": "SMCO THE PARKWAY GENERAL TRIAS CAVITE",
    "SVI SM EAST ORTIGAS": "SVI ORTIGAS",
    "SMCo DASSALITRAN": "SMCO DAS-SALITRAN",
    "SMCo CEDAR PEAK BAGUIO": "SMCo CEDAR PEAK",
    "SMCo CHERRY SUMULONG": "SMCO ANTIPOLO",
    "SVI ANTIPOLO": "SVI COGEO ANTIPOLO",
    "SMCo AGORA LUCENA": "SMCO CM RECTO LUCENA",
    "SMCo METRO PLAZA VICAS CAMARIN": "SMCo CAMARIN",
    "SMCo PARKWAY GENERAL TRIAS CAVITE": "SMCo THE PARKWAY GENERAL TRIAS CAVITE",
    "SSMI - CONGRESSIONAL": "SSM  CONGRESSIONAL",
    "SMCo SAN FERNANDO PAMPANGA": "SMCO TELABASTAGAN"
}


def _sm_norm(s):
    return " ".join(unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper().replace(".", "").split())


def resolve_sm_store(name):
    """Return the SM_STORES key for a source SiteName, or None."""
    n = _sm_norm(name)
    aliases = {_sm_norm(k): v for k, v in SM_STORE_ALIASES.items()}
    stores = {_sm_norm(k): k for k in SM_STORES}
    n = _sm_norm(aliases.get(n, n))
    if n in stores:
        return stores[n]
    # shortcut: SM cuts names at 35 chars; prefix match only when unique
    if len(n) >= 35:
        hits = [k for nk, k in stores.items() if nk.startswith(n)]
        if len(hits) == 1:
            return hits[0]
    return None

async def sm_v2_backtrack_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        pos = {}
        for node in list(root.findall('document')) + list(root.findall('row')):
            if node.tag == 'document':
                src_header = node.find('header')
                src_body = node.find('body')
                src_articles = src_body.findall('article') if src_body is not None else []
            else:
                src_header, src_articles = node, [node]
            if src_header is None:
                continue
            po = pos.setdefault(get_name(src_header, 'DocumentNumber'), {'header': src_header, 'articles': []})
            po['articles'].extend(src_articles)

        xml_root = ET.Element("xml")
        no_sites = set()

        for poNumber, po in pos.items():
            src_header = po['header']
            sitename = get_name(src_header, 'SiteName')
            dateEntry = get_name(src_header, 'DateEntry')
            dateReceipt = get_name(src_header, 'DateReceipt')
            dateCancel = get_name(src_header, 'DateCancel')

            prefix = sitename.upper()
            if prefix.startswith("SMCO"):
                cardcode = "C16-12280"
                cardname = "SANFORD MARKETING CORPORATION"
            elif prefix.startswith("SVI"):
                cardcode = "C16-12279"
                cardname = "SUPERVALUE INC."
            elif prefix.startswith("SSM"):
                cardcode = "C16-12278"
                cardname = "SUPER SHOPPING MARKET INC."
            elif prefix.startswith("PSI"):
                cardcode = "C16-12092"
                cardname = "PASIG SUPERMARKET INC."
            else:
                cardcode = get_name(src_header, 'SiteCode')
                cardname = sitename

            resolved_name = resolve_sm_store(sitename)

            if resolved_name:
                warehouse = SM_STORES[resolved_name].get("Warehouse", "")
                item_warehouse = SM_STORES[resolved_name].get("ItemWarehouse", "")
            else:
                warehouse = ""
                item_warehouse = ""
                resolved_name = sitename
                no_sites.add(f"{poNumber} - {sitename}")

            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'cardcode').text = cardcode
            ET.SubElement(header, 'cardname').text = cardname
            ET.SubElement(header, 'dateReceipt').text = dateEntry
            ET.SubElement(header, 'dateDelivery').text = dateReceipt
            ET.SubElement(header, 'Warehouse').text = warehouse
            ET.SubElement(header, 'ShipToCode').text = resolved_name.upper()

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification,
                          'Remarks').text = f"PO# {poNumber} SM - {resolved_name} \n CANCEL DATE: {dateCancel}"

            # Aggregate articles by SKU
            aggregated_items = {}

            for src_article in po['articles']:
                sku_key = get_name(src_article, 'SKUMatCode')
                product_data = SM_PRICE.get(sku_key)

                if not product_data:
                    print(f"Warning: SKU {sku_key} not found in SM Items")
                    continue

                try:
                    qty = float(get_name(src_article, 'BuyQty') or 0)
                except ValueError:
                    qty = 0

                if sku_key in aggregated_items:
                    aggregated_items[sku_key]['qty'] += qty
                else:
                    aggregated_items[sku_key] = {
                        'qty': qty,
                        'data': product_data,
                        'discount2': get_name(src_article, 'Discount2'),
                    }

            # Body
            body = ET.SubElement(document, 'body')
            total = 0

            for sku_key, item in aggregated_items.items():
                sm_data = item['data']
                qty = item['qty']
                unit_price = float(str(sm_data['unit_price']).replace(',', ''))
                total += unit_price * qty

                article = ET.SubElement(body, 'article')
                ET.SubElement(article, 'qty').text = f"{qty:g}"
                ET.SubElement(article, 'uom').text = 'PCS'
                ET.SubElement(article, 'discount2').text = item['discount2']
                ET.SubElement(article, 'SKU').text = sm_data['platform_item_code']
                ET.SubElement(article, 'skuDescription').text = sm_data['platform_item_name']
                ET.SubElement(article, 'price').text = sm_data['unit_price']
                ET.SubElement(article, 'discount1').text = sm_data['regular_discount_remarks']
                ET.SubElement(article, 'Warehouse').text = item_warehouse

            ET.SubElement(footer, 'poCost').text = str(round(total, 2))

        pprint.pprint(f"{no_sites}")
        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)

async def sm_v2_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        pos = {}
        for row in root.findall('row'):
            po = pos.setdefault(get_name(row, 'DocumentNumber'), {'header': row, 'rows': []})
            po['rows'].append(row)

        xml_root = ET.Element("xml")
        no_sites = set()

        for poNumber, po in pos.items():
            src_header = po['header']
            sitename = get_name(src_header, 'SiteName')
            dateEntry = get_name(src_header, 'DateEntry')
            dateReceipt = get_name(src_header, 'DateReceipt')
            dateCancel = get_name(src_header, 'DateCancel')

            prefix = sitename.upper()
            if prefix.startswith("SMCO"):
                cardcode = "C16-12280"
                cardname = "SANFORD MARKETING CORPORATION"
            elif prefix.startswith("SVI"):
                cardcode = "C16-12279"
                cardname = "SUPERVALUE INC."
            elif prefix.startswith("SSM"):
                cardcode = "C16-12278"
                cardname = "SUPER SHOPPING MARKET INC."
            elif prefix.startswith("PSI"):
                cardcode = "C16-12092"
                cardname = "PASIG SUPERMARKET INC."
            else:
                cardcode = get_name(src_header, 'SiteCode')
                cardname = sitename

            resolved_name = resolve_sm_store(sitename)

            if resolved_name:
                warehouse = SM_STORES[resolved_name].get("Warehouse", "")
                item_warehouse = SM_STORES[resolved_name].get("ItemWarehouse", "")
            else:
                warehouse = ""
                item_warehouse = ""
                resolved_name = sitename
                no_sites.add(f"{poNumber} - {sitename}")

            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'cardcode').text = cardcode
            ET.SubElement(header, 'cardname').text = cardname
            ET.SubElement(header, 'dateReceipt').text = dateEntry
            ET.SubElement(header, 'dateDelivery').text = dateReceipt
            ET.SubElement(header, 'Warehouse').text = warehouse
            ET.SubElement(header, 'ShipToCode').text = resolved_name.upper()

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification,
                          'Remarks').text = f"PO# {poNumber} SM - {resolved_name} \n CANCEL DATE: {dateCancel}"

            # Aggregate articles by SKU
            aggregated_items = {}

            for row in po['rows']:
                sku_key = get_name(row, 'SKUMatCode')
                product_data = SM_PRICE.get(sku_key)

                if not product_data:
                    print(f"Warning: SKU {sku_key} not found in SM Items")
                    continue

                try:
                    qty = float(get_name(row, 'BuyQty') or 0)
                except ValueError:
                    qty = 0

                if sku_key in aggregated_items:
                    aggregated_items[sku_key]['qty'] += qty
                else:
                    aggregated_items[sku_key] = {
                        'qty': qty,
                        'data': product_data,
                        'discount2': get_name(row, 'Discount2'),
                    }

            # Body
            body = ET.SubElement(document, 'body')
            total = 0

            for sku_key, item in aggregated_items.items():
                sm_data = item['data']
                qty = item['qty']
                unit_price = float(str(sm_data['unit_price']).replace(',', ''))
                total += unit_price * qty

                article = ET.SubElement(body, 'article')
                ET.SubElement(article, 'qty').text = f"{qty:g}"
                ET.SubElement(article, 'uom').text = 'PCS'
                ET.SubElement(article, 'discount2').text = item['discount2']
                ET.SubElement(article, 'SKU').text = sm_data['platform_item_code']
                ET.SubElement(article, 'skuDescription').text = sm_data['platform_item_name']
                ET.SubElement(article, 'price').text = sm_data['unit_price']
                ET.SubElement(article, 'discount1').text = sm_data['regular_discount_remarks']
                ET.SubElement(article, 'Warehouse').text = item_warehouse

            ET.SubElement(footer, 'poCost').text = str(round(total, 2))

        pprint.pprint(f"{no_sites}")
        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)

# ADRE
async def sm_grn(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        for row in root.findall('row'):
            key = (
                get_name(row, 'buisnessName'),
                get_name(row, 'title'),
                get_name(row, 'date'),
                get_name(row, 'vendorCode'),
                get_name(row, 'vendorName'),
                get_name(row, 'receiptDate'),
                get_name(row, 'TermsandDiscount'),
                get_name(row, 'SiteCode'),
                get_name(row, 'SiteName'),
                get_name(row, 'ShipTo'),
                get_name(row, 'GRNumber'),
                get_name(row, 'PONumber'),
                get_name(row, 'CancelDate'),
                get_name(row, 'Totalarticles'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (buisnessName, title, date, vendorCode, vendorName, receiptDate, TermsandDiscount, SiteCode, SiteName,
             ShipTo, GRNumber, PONumber, CancelDate, Totalarticles), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'buisnessName').text = buisnessName
            ET.SubElement(header, 'title').text = title
            ET.SubElement(header, 'date').text = date
            ET.SubElement(header, 'vendorCode').text = vendorCode
            ET.SubElement(header, 'vendorName').text = vendorName
            ET.SubElement(header, 'receiptDate').text = receiptDate
            ET.SubElement(header, 'TermsandDiscount').text = TermsandDiscount
            ET.SubElement(header, 'SiteCode').text = SiteCode
            ET.SubElement(header, 'SiteName').text = SiteName
            ET.SubElement(header, 'ShipTo').text = ShipTo
            ET.SubElement(header, 'GRNumber').text = GRNumber
            ET.SubElement(header, 'PONumber').text = PONumber
            ET.SubElement(header, 'CancelDate').text = CancelDate
            ET.SubElement(header, 'Totalarticles').text = Totalarticles

            for row in rows:
                article = ET.SubElement(document, 'documentDetails')
                ET.SubElement(article, 'ArticleNumber').text = get_name(row, 'ArticleNumber')
                ET.SubElement(article, 'ArticleDescription').text = get_name(row, 'ArticleDescription')
                ET.SubElement(article, 'UPC').text = get_name(row, 'UPC')
                ET.SubElement(article, 'UOM').text = get_name(row, 'UOM')
                ET.SubElement(article, 'ReceivedQty').text = get_name(row, 'ReceivedQty')

            # Footer
            ET.SubElement(document, 'ImportantRemarks').text = get_name(row, 'ImportantRemarks')

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        return failed_conversion_message(e)

async def sm_v1_sap_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()
        po_groups = {}

        for row in root.findall('row'):
            key = (
                get_name(row, 'DocumentTitle'),
                get_name(row, 'CompanyName'),
                get_name(row, 'PostDate'),
                get_name(row, 'PostTime'),
                get_name(row, 'VendorName'),
                get_name(row, 'VendorCode'),
                get_name(row, 'TermsDiscount'),
                get_name(row, 'SiteCode'),
                get_name(row, 'SiteName'),
                get_name(row, 'SiteAddress'),
                get_name(row, 'SiteTIN'),
                get_name(row, 'PONo'),
                get_name(row, 'CreationDate'),
                get_name(row, 'CancelDate'),
                get_name(row, 'DeliveryDate'),
                get_name(row, 'OrderType'),
                get_name(row, 'TotalAmount'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")
        no_sites = set()

        # 1. Warehouse
        # 2. Delivery Date (DateReceipt - h[14])
        # 3. Customer/Store Name (resolved SiteName - h[8])
        def get_sort_key(item):
            h, _ = item
            effective_name = resolve_sm_store(h[8]) or h[8]
            store_info = SM_STORES.get(effective_name, {})

            date_str = h[14]
            try:
                parts = date_str.split("/")
                sortable_date = f"{parts[2]}/{parts[0]}/{parts[1]}"  # → "2026/05/12"
            except Exception:
                sortable_date = date_str

            return (
                store_info.get("Warehouse", ""),  # 1. Warehouse
                sortable_date,  # 2. DateReceipt (converted for correct sort)
                effective_name.upper()  # 3. Store name (case-insensitive alpha sort)
            )

        for key, rows in sorted(po_groups.items(), key=get_sort_key):
            (DocumentType, CompanyName, PostDate, PostTime, VendorName, VendorCode,
             TermsDiscount, SiteCode, SiteName, SiteAddress, SiteTIN, DocumentNumber,
             DateEntry, DateCancel, DateReceipt, DeliveryMessage, TotalAmount) = key

            total = 0
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'DocumentType').text = DocumentType

            card_code = ""
            card_name = ""
            warehouse = ""
            item_warehouse = ""

            prefix = SiteName.upper()
            if prefix.startswith("SMCO"):
                card_code = "C16-12280"
                card_name = "SANFORD MARKETING CORPORATION"
            elif prefix.startswith("SVI"):
                card_code = "C16-12279"
                card_name = "SUPERVALUE INC."
            elif prefix.startswith("SSM"):
                card_code = "C16-12278"
                card_name = "SUPER SHOPPING MARKET INC."
            elif prefix.startswith("PSI"):
                card_code = "C16-12092"
                card_name = "PASIG SUPERMARKET INC."

            resolved_name = resolve_sm_store(SiteName)

            if resolved_name:
                warehouse = SM_STORES[resolved_name].get("Warehouse", "")
                item_warehouse = SM_STORES[resolved_name].get("ItemWarehouse", "")
                SiteName = resolved_name
            else:
                no_sites.add(f"{DocumentNumber} - {SiteName}")

            ET.SubElement(header, 'SiteCode').text = card_code
            ET.SubElement(header, 'CompanyName').text = card_name
            ET.SubElement(header, 'PostDate').text = PostDate
            ET.SubElement(header, 'PostTime').text = PostTime
            ET.SubElement(header, 'VendorName').text = VendorName
            ET.SubElement(header, 'VendorCode').text = VendorCode
            ET.SubElement(header, 'TermsDiscount').text = TermsDiscount
            ET.SubElement(header, 'SiteName').text = SiteName
            ET.SubElement(header, 'SiteAddress').text = SiteAddress
            ET.SubElement(header, 'SiteTIN').text = SiteTIN
            ET.SubElement(header, 'DocumentNumber').text = DocumentNumber
            ET.SubElement(header, 'DateEntry').text = DateEntry
            ET.SubElement(header, 'DateCancel').text = DateCancel
            ET.SubElement(header, 'DateReceipt').text = DateReceipt
            ET.SubElement(header, 'DiscountMessage').text = ''
            ET.SubElement(header, 'ArticleCount').text = ''
            ET.SubElement(header, 'DeliveryMessage').text = DeliveryMessage
            ET.SubElement(header, 'Remarks').text = f"PO# {DocumentNumber} - SM V1 \n CANCEL DATE: {DateCancel}"
            ET.SubElement(header, 'Warehouse').text = warehouse
            ET.SubElement(header, 'ShipToCode').text = SiteName.upper()

            body = ET.SubElement(document, 'body')

            LineNumber = 0
            aggregated_items = {}

            for row in rows:
                sku_key = get_name(row, 'ArticleCode')
                product_data = SM_PRICE.get(sku_key)

                if not product_data:
                    print(f"Warning: SKU {sku_key} not found in SM Items")
                    continue

                try:
                    qty = float(get_name(row, 'Qty') or 0)
                except ValueError:
                    qty = 0

                if sku_key in aggregated_items:
                    aggregated_items[sku_key]['total_qty'] += qty
                else:
                    aggregated_items[sku_key] = {
                        'total_qty': qty,
                        'platform_item_code': product_data['platform_item_code'],
                        'platform_item_name': product_data['platform_item_name'],
                        'unit_price': float(str(product_data['unit_price']).replace(',', '')),
                        'display_price': product_data['unit_price'],
                        'discount': product_data['regular_discount'],
                        'discount_remarks': product_data['regular_discount_remarks'],
                        'BuyUM': get_name(row, 'UOM'),
                        'UPC': get_name(row, 'Barcode'),
                        'Package': get_name(row, 'Package'),
                        'SellUM': get_name(row, 'SellUOM')
                    }

            for sku_key, item in aggregated_items.items():
                LineNumber += 1
                article = ET.SubElement(body, 'article')

                item_total_price = item['unit_price'] * item['total_qty']
                total += item_total_price

                ET.SubElement(article, 'LineNumber').text = str(LineNumber)
                ET.SubElement(article, 'SKUMatCode').text = str(item['platform_item_code'])
                ET.SubElement(article, 'Description').text = str(item['platform_item_name'])
                ET.SubElement(article, 'BuyQty').text = str(item['total_qty'])
                ET.SubElement(article, 'BuyCost').text = str(item['display_price'])
                ET.SubElement(article, 'Discount').text = str(item['discount'])
                ET.SubElement(article, 'DiscountRemarks').text = str(item['discount_remarks'])
                ET.SubElement(article, 'BuyUM').text = str(item['BuyUM'])
                ET.SubElement(article, 'UPC').text = str(item['UPC'])
                ET.SubElement(article, 'Package').text = str(item['Package'])
                ET.SubElement(article, 'SellUM').text = str(item['SellUM'])
                ET.SubElement(article, 'Warehouse').text = item_warehouse

            # Footer
            footer = ET.SubElement(document, 'footer')
            ET.SubElement(footer, 'TotalAmount').text = "{:.2f}".format(total)

        pprint.pprint(f"{no_sites}")
        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)

async def sm_v1_sap_multi_site_consolidation_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()
        po_groups = {}

        for row in root.findall('row'):
            key = (
                get_name(row, 'DocumentTitle'),
                get_name(row, 'CompanyName'),
                get_name(row, 'PostDate'),
                get_name(row, 'PostTime'),
                get_name(row, 'VendorName'),
                get_name(row, 'VendorCode'),
                get_name(row, 'TermsDiscount'),
                get_name(row, 'SiteCode'),
                get_name(row, 'SiteName'),
                get_name(row, 'SiteAddress'),
                get_name(row, 'SiteTIN'),
                get_name(row, 'PONo'),
                get_name(row, 'CreationDate'),
                get_name(row, 'CancelDate'),
                get_name(row, 'DeliveryDate'),
                get_name(row, 'OrderType'),
                get_name(row, 'TotalAmount'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")
        no_sites = set()

        self_mapping = {
            "SMCo THE PARKWAY GENERAL TRIAS CAVI": "SMCO PARKWAY GENERAL TRIAS",
            "SVI SM EAST ORTIGAS": "SVI ORTIGAS",
            "SMCo DASSALITRAN": "SMCO DAS-SALITRAN",
            "SMCo CEDAR PEAK BAGUIO": "SMCo CEDAR PEAK",
            "SMCo CHERRY SUMULONG": "SMCo ANTIPOLO",
            "SVI ANTIPOLO": "SVI COGEO ANTIPOLO",
            "SMCo AGORA LUCENA": "SMCO CM RECTO LUCENA",
            "SMCo METRO PLAZA VICAS CAMARIN": "SMCo CAMARIN"
        }

        # 1. Warehouse
        # 2. Delivery Date (DateReceipt - h[14])
        # 3. Customer/Store Name (resolved SiteName - h[8])
        def get_sort_key(item):
            h, _ = item
            effective_name = self_mapping.get(h[8], h[8])
            store_info = SM_STORES.get(effective_name, {})

            date_str = h[14]
            try:
                parts = date_str.split("/")
                sortable_date = f"{parts[2]}/{parts[0]}/{parts[1]}"  # → "2026/05/12"
            except Exception:
                sortable_date = date_str

            return (
                store_info.get("Warehouse", ""),  # 1. Warehouse
                sortable_date,  # 2. DateReceipt (converted for correct sort)
                effective_name.upper()  # 3. Store name (case-insensitive alpha sort)
            )

        for key, rows in sorted(po_groups.items(), key=get_sort_key):
            (DocumentType, CompanyName, PostDate, PostTime, VendorName, VendorCode,
             TermsDiscount, SiteCode, SiteName, SiteAddress, SiteTIN, DocumentNumber,
             DateEntry, DateCancel, DateReceipt, DeliveryMessage, TotalAmount) = key

            total = 0
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'DocumentType').text = DocumentType

            card_code = ""
            card_name = ""
            warehouse = ""
            item_warehouse = ""

            store = SM_STORES.get(SiteName, {})
            self_store = self_mapping.get(SiteName, "")

            if self_store:
                SiteName = self_store

            if self_store in SM_STORES:
                curr_store = SM_STORES.get(self_store, "")
                card_code = curr_store.get("CardCode", "")
                card_name = curr_store.get("CardName", "")
                warehouse = curr_store.get("Warehouse", "")
                item_warehouse = curr_store.get("ItemWarehouse", "")

            elif store or SiteName in SM_STORES:
                card_code = store.get("CardCode", "Unknown")
                card_name = store.get("CardName", "Unknown")
                warehouse = store.get("Warehouse", "")
                item_warehouse = store.get("ItemWarehouse", "")

            else:
                no_sites.add(f"{DocumentNumber} - {SiteName}")

            ET.SubElement(header, 'SiteCode').text = card_code
            ET.SubElement(header, 'CompanyName').text = card_name
            ET.SubElement(header, 'PostDate').text = PostDate
            ET.SubElement(header, 'PostTime').text = PostTime
            ET.SubElement(header, 'VendorName').text = VendorName
            ET.SubElement(header, 'VendorCode').text = VendorCode
            ET.SubElement(header, 'TermsDiscount').text = TermsDiscount
            ET.SubElement(header, 'SiteName').text = SiteName
            ET.SubElement(header, 'SiteAddress').text = SiteAddress
            ET.SubElement(header, 'SiteTIN').text = SiteTIN
            ET.SubElement(header, 'DocumentNumber').text = DocumentNumber
            ET.SubElement(header, 'DateEntry').text = DateEntry
            ET.SubElement(header, 'DateCancel').text = DateCancel
            ET.SubElement(header, 'DateReceipt').text = DateReceipt
            ET.SubElement(header, 'DiscountMessage').text = ''
            ET.SubElement(header, 'ArticleCount').text = ''
            ET.SubElement(header, 'DeliveryMessage').text = DeliveryMessage
            ET.SubElement(header, 'Remarks').text = f"PO# {DocumentNumber} - SM V1 \n CANCEL DATE: {DateCancel}"
            ET.SubElement(header, 'Warehouse').text = warehouse
            ET.SubElement(header, 'ShipToCode').text = SiteName.upper()

            body = ET.SubElement(document, 'body')

            LineNumber = 0
            aggregated_items = {}

            for row in rows:
                sku_key = get_name(row, 'ArticleCode')
                product_data = SM_PRICE.get(sku_key)

                if not product_data:
                    print(f"Warning: SKU {sku_key} not found in SM Items")
                    continue

                try:
                    qty = float(get_name(row, 'Qty') or 0)
                except ValueError:
                    qty = 0

                if sku_key in aggregated_items:
                    aggregated_items[sku_key]['total_qty'] = qty
                else:
                    aggregated_items[sku_key] = {
                        'total_qty': qty,
                        'platform_item_code': product_data['platform_item_code'],
                        'platform_item_name': product_data['platform_item_name'],
                        'unit_price': float(str(product_data['unit_price']).replace(',', '')),
                        'display_price': product_data['unit_price'],
                        'discount': product_data['regular_discount'],
                        'discount_remarks': product_data['regular_discount_remarks'],
                        'BuyUM': get_name(row, 'UOM'),
                        'UPC': get_name(row, 'Barcode'),
                        'Package': get_name(row, 'Package'),
                        'SellUM': get_name(row, 'SellUOM')
                    }

            for sku_key, item in aggregated_items.items():
                LineNumber += 1
                article = ET.SubElement(body, 'article')

                item_total_price = item['unit_price'] * item['total_qty']
                total = item_total_price

                ET.SubElement(article, 'LineNumber').text = str(LineNumber)
                ET.SubElement(article, 'SKUMatCode').text = str(item['platform_item_code'])
                ET.SubElement(article, 'Description').text = str(item['platform_item_name'])
                ET.SubElement(article, 'BuyQty').text = str(item['total_qty'])
                ET.SubElement(article, 'BuyCost').text = str(item['display_price'])
                ET.SubElement(article, 'Discount').text = str(item['discount'])
                ET.SubElement(article, 'DiscountRemarks').text = str(item['discount_remarks'])
                ET.SubElement(article, 'BuyUM').text = str(item['BuyUM'])
                ET.SubElement(article, 'UPC').text = str(item['UPC'])
                ET.SubElement(article, 'Package').text = str(item['Package'])
                ET.SubElement(article, 'SellUM').text = str(item['SellUM'])
                ET.SubElement(article, 'Warehouse').text = item_warehouse

            # Footer
            footer = ET.SubElement(document, 'footer')
            ET.SubElement(footer, 'TotalAmount').text = "{:.2f}".format(total)

        pprint.pprint(f"{no_sites}")
        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)

# Adre
async def sm_v1_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()
        po_groups = {}

        for row in root.findall('row'):
            key = (
                get_name(row, 'DocumentType'),
                get_name(row, 'CompanyName'),
                get_name(row, 'PostDate'),
                get_name(row, 'PostTime'),
                get_name(row, 'VendorName'),
                get_name(row, 'VendorCode'),
                get_name(row, 'TermsDiscount'),
                get_name(row, 'SiteCode'),
                get_name(row, 'SiteName'),
                get_name(row, 'SiteAddress'),
                get_name(row, 'SiteTIN'),
                get_name(row, 'DocumentNumber'),
                get_name(row, 'DateEntry'),
                get_name(row, 'DateCancel'),
                get_name(row, 'DateReceipt'),
                get_name(row, 'DiscountMessage'),
                get_name(row, 'DeliveryMessage'),
                get_name(row, 'TotalAmount'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (DocumentType, CompanyName, PostDate, PostTime, VendorName, VendorCode, TermsDiscount, SiteCode, SiteName,
             SiteAddress, SiteTIN, DocumentNumber, DateEntry, DateCancel, DateReceipt,
             DiscountMessage,
             DeliveryMessage, TotalAmount), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'DocumentType').text = DocumentType
            ET.SubElement(header, 'CompanyName').text = CompanyName
            ET.SubElement(header, 'PostDate').text = PostDate
            ET.SubElement(header, 'PostTime').text = PostTime
            ET.SubElement(header, 'VendorName').text = VendorName
            ET.SubElement(header, 'VendorCode').text = VendorCode
            ET.SubElement(header, 'TermsDiscount').text = TermsDiscount
            ET.SubElement(header, 'SiteCode').text = SiteCode
            ET.SubElement(header, 'SiteName').text = SiteName
            ET.SubElement(header, 'SiteAddress').text = SiteAddress
            ET.SubElement(header, 'SiteTIN').text = SiteTIN
            ET.SubElement(header, 'DocumentNumber').text = DocumentNumber
            ET.SubElement(header, 'DateEntry').text = DateEntry
            ET.SubElement(header, 'DateCancel').text = DateCancel
            ET.SubElement(header, 'DateReceipt').text = DateReceipt
            ET.SubElement(header, 'DiscountMessage').text = ''
            ET.SubElement(header, 'ArticleCount').text = ''
            ET.SubElement(header, 'DeliveryMessage').text = DeliveryMessage

            body = ET.SubElement(document, 'body')
            LineNumber = 0
            for row in rows:
                article = ET.SubElement(body, 'article')
                LineNumber += 1
                ET.SubElement(article, 'LineNumber').text = str(LineNumber)
                ET.SubElement(article, 'SKUMatCode').text = get_name(row, 'SKUMatCode')

                ArticleDescription = ET.SubElement(article, 'ArticleDescription')
                ET.SubElement(ArticleDescription, 'Description').text = get_name(row, 'Description')
                ET.SubElement(ArticleDescription, 'Discount').text = get_name(row, 'Discount1')
                ET.SubElement(article, 'UPC').text = get_name(row, 'UPC')
                ET.SubElement(article, 'BuyQty').text = get_name(row, 'BuyQty')
                ET.SubElement(article, 'BuyCost').text = get_name(row, 'BuyCost')
                ET.SubElement(article, 'BuyUM').text = get_name(row, 'BuyUM')
                ET.SubElement(article, 'Package').text = get_name(row, 'Package')
                ET.SubElement(article, 'SellUM').text = get_name(row, 'SellUM')

            # Footer
            footer = ET.SubElement(document, 'footer')
            ET.SubElement(footer, 'TotalAmount').text = ''
            ET.SubElement(footer, 'TotalAmount').text = TotalAmount
            ET.SubElement(footer, 'ImportantNotification').text = get_name(row, 'ImportantNotification')

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        return failed_conversion_message(e)

async def waltermart_xml(uploaded_file):
    try:
        content = await uploaded_file.read()
        filename = uploaded_file.filename.lower()

        xml_roots = []

        # XML
        if filename.endswith(".xml"):
            tree = ET.parse(BytesIO(content))
            xml_roots.append(tree.getroot())

        # ZIP
        elif filename.endswith(".zip"):
            with ZipFile(BytesIO(content)) as z:
                for name in z.namelist():
                    if name.lower().endswith(".xml"):
                        xml_data = z.read(name)
                        tree = ET.parse(BytesIO(xml_data))
                        xml_roots.append(tree.getroot())

        # RAR
        elif filename.endswith(".rar"):
            with rarfile.RarFile(BytesIO(content)) as r:
                for name in r.namelist():
                    if name.lower().endswith(".xml"):
                        xml_data = r.read(name)
                        tree = ET.parse(BytesIO(xml_data))
                        xml_roots.append(tree.getroot())

        else:
            raise Exception("Unsupported file type")

        root = ET.Element("documents")

        po_groups = {}

        # Gather rows from all XML files
        for source_root in xml_roots:

            for xml_row in source_root.findall("row"):

                po_number = get_name(xml_row, "poNumber")

                if po_number not in po_groups:
                    po_groups[po_number] = []

                po_groups[po_number].append(xml_row)

        def sort_key(item):

            _, rows = item

            first_row = rows[0]

            location = get_name(first_row, "location").upper()

            date_str = get_name(first_row, "dateReceipt")

            vendor_name = get_name(first_row, "vendorName").upper()

            try:
                delivery_date = datetime.strptime(
                    date_str,
                    "%m/%d/%Y"
                )
            except Exception:
                delivery_date = datetime.min

            return (
                location,
                delivery_date,
                vendor_name
            )

        sorted_groups = sorted(
            po_groups.items(),
            key=sort_key
        )

        for po_number, rows in sorted_groups:

            document = ET.SubElement(
                root,
                "document"
            )

            header = ET.SubElement(
                document,
                "header"
            )

            first_row = rows[0]

            # location = (
            #     getName(first_row, "company")
            #     .replace(",", "")
            #     + " - "
            #     + getName(first_row, "location")
            #         .replace("WALTERMART-", "")
            #         .replace(" WM ", '')
            #         .replace(" PROD", '')
            # )

            location = " ".join((
                                        get_name(first_row, "company")
                                        .replace(",", "")
                                        + " - "
                                        + get_name(first_row, "location")
                                        .replace("WALTERMART-", "")
                                        .replace("WM", "")
                                        .replace("PROD", "")
            ).split())

            ET.SubElement(
                header,
                "location"
            ).text = location

            ET.SubElement(
                header,
                "poNumber"
            ).text = po_number

            ET.SubElement(
                header,
                "cardcode"
            ).text = "C19-00234"

            ET.SubElement(
                header,
                "cardname"
            ).text = "WALTERMART SUPERMARKET INC."

            created_date = transformDateSlashes(
                get_name(first_row, "dateEntry")
            )

            delivery_date = transformDateSlashes(
                get_name(first_row, "dateReceipt")
            )

            cancel_date = transformDateSlashes(
                get_name(first_row, "dateCancel")
            )

            ET.SubElement(
                header,
                "dateEntry"
            ).text = created_date

            ET.SubElement(
                header,
                "dateReceipt"
            ).text = delivery_date

            ET.SubElement(
                header,
                "dateCancel"
            ).text = cancel_date

            footer = ET.SubElement(
                document,
                "footer"
            )

            important_notification = ET.SubElement(
                footer,
                "ImportantNotification"
            )

            ET.SubElement(
                important_notification,
                "Remarks"
            ).text = (
                f"PO# {po_number} - WALTERMART\n"
                f"CANCEL DATE: {cancel_date}"
            )

            body = ET.SubElement(
                document,
                "body"
            )

            total = 0

            for xml_row in rows:

                sku = get_name(
                    xml_row,
                    "SKU"
                ).strip()

                item = WALTERMART_ITEMS.get(sku)

                if not item:
                    print(
                        f"SKU NOT FOUND: {sku}"
                    )
                    continue

                article = ET.SubElement(
                    body,
                    "article"
                )

                qty = to_float(
                    get_name(
                        xml_row,
                        "buyQuantity"
                    )
                )

                price = to_float(
                    item["unit_price"]
                )

                total += qty * price

                ET.SubElement(
                    article,
                    "lineNumber"
                ).text = get_name(
                    xml_row,
                    "lineNumber"
                )

                ET.SubElement(
                    article,
                    "SKU"
                ).text = item[
                    "platform_item_code"
                ]

                ET.SubElement(
                    article,
                    "skuDescription"
                ).text = item[
                    "platform_item_name"
                ]

                ET.SubElement(
                    article,
                    "buyQuantity"
                ).text = get_name(
                    xml_row,
                    "buyQuantity"
                )

                ET.SubElement(
                    article,
                    "buyCost"
                ).text = item[
                    "unit_price"
                ]

                ET.SubElement(
                    article,
                    "discountRemarks"
                ).text = item[
                    "regular_discount_remarks"
                ]

                ET.SubElement(
                    article,
                    "selUm"
                ).text = get_name(
                    xml_row,
                    "selUm"
                )

                ET.SubElement(
                    article,
                    "Warehouse"
                ).text = (
                    "TPF-GLM"
                    if str(item["platform_item_name"]).upper().startswith("MILKITA")
                    else "M-GLM"
                )

            ET.SubElement(
                header,
                "poCost"
            ).text = str(total)

        xml_bytes = BytesIO()

        output_file = (
            f"{uploaded_file.filename}_converted.xml"
        )

        ET.ElementTree(root).write(
            xml_bytes,
            encoding="utf-8",
            xml_declaration=True
        )

        return (
            "Success",
            f"Converted file saved:\n{output_file}",
            xml_bytes.getvalue()
        )

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)

async def waltermart_adre_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()
        po_groups = {}

        for row in root.findall('row'):
            key = (
                get_name(row, 'title'),
                get_name(row, 'systemdate'),
                get_name(row, 'systemtime'),
                get_name(row, 'vendorName'),
                get_name(row, 'company'),
                get_name(row, 'departmentName'),
                get_name(row, 'poNumber'),
                get_name(row, 'vendorCode'),
                get_name(row, 'location'),
                get_name(row, 'poDepartment'),
                get_name(row, 'poSubDepartment'),
                get_name(row, 'dateEntry'),
                get_name(row, 'typeOfTag'),
                get_name(row, 'OrderType'),
                get_name(row, 'dateReceipt'),
                get_name(row, 'dateCancel'),
                get_name(row, 'totalmsg'),
                get_name(row, 'poCost'),
                get_name(row, 'poRetail'),
                get_name(row, 'discount1'),
                get_name(row, 'discount2'),
                get_name(row, 'note1'),
                get_name(row, 'note2'),
                get_name(row, 'receiverNote1'),
                get_name(row, 'orderedBy'),
                get_name(row, 'approvedBy'),
                get_name(row, 'VerifiedBy'),
                get_name(row, 'Receivedby'),
                get_name(row, 'dateReceived'),
                get_name(row, 'invNo'),
                get_name(row, 'referenceNumber'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (title,
             systemdate,
             systemtime,
             vendorName,
             company,
             departmentName,
             poNumber,
             vendorCode,
             location,
             poDepartment,
             poSubDepartment,
             dateEntry,
             typeOfTag,
             OrderType,
             dateReceipt,
             dateCancel,
             totalmsg,
             poCost,
             poRetail,
             discount1,
             discount2,
             note1,
             note2,
             receiverNote1,
             orderedBy,
             approvedBy,
             VerifiedBy,
             Receivedby,
             dateReceived,
             invNo,
             referenceNumber,
             ), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'title').text = title

            systemDate = transformDateSlashes(systemdate)
            ET.SubElement(header, 'systemdate').text = systemDate
            # ET.SubElement(header, 'systemtime').text = systemtime
            ET.SubElement(header, 'vendorName').text = vendorName
            ET.SubElement(header, 'company').text = company
            ET.SubElement(header, 'departmentName').text = departmentName
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'vendorCode').text = vendorCode
            ET.SubElement(header, 'location').text = location
            ET.SubElement(header, 'poDepartment').text = poDepartment
            ET.SubElement(header, 'poSubDepartment').text = poSubDepartment
            dateEntry = transformDateSlashes(dateEntry)
            ET.SubElement(header, 'dateEntry').text = dateEntry
            ET.SubElement(header, 'typeOfTag').text = typeOfTag
            ET.SubElement(header, 'orderType').text = OrderType
            dateReceipt = transformDateSlashes(dateReceipt)
            dateCancel = transformDateSlashes(dateCancel)
            ET.SubElement(header, 'dateReceipt').text = dateReceipt
            ET.SubElement(header, 'dateCancel').text = dateCancel
            ET.SubElement(header, 'poTerms').text = ''
            ET.SubElement(header, 'poTagging').text = ''
            ET.SubElement(header, 'label').text = ''
            ET.SubElement(header, 'poType').text = ''

            for row in rows:
                article = ET.SubElement(document, 'article')
                ET.SubElement(article, 'poDepartment').text = get_name(row, 'poDepartment')
                ET.SubElement(article, 'skuClass').text = get_name(row, 'skuClass')
                ET.SubElement(article, 'skuSubClass').text = get_name(row, 'skuSubClass')
                ET.SubElement(article, 'sku').text = get_name(row, 'SKU')
                ET.SubElement(article, 'skuDescription').text = get_name(row, 'skuDescription')
                ET.SubElement(article, 'vendorPartNumber').text = get_name(row, 'vendorPartNumber')
                ET.SubElement(article, 'upc').text = get_name(row, 'upc')
                ET.SubElement(article, 'buyQuantity').text = get_name(row, 'buyQuantity')
                ET.SubElement(article, 'buyCost').text = get_name(row, 'buyCost')
                ET.SubElement(article, 'netBuyCost').text = get_name(row, 'netBuyCost')
                ET.SubElement(article, 'buyUM').text = get_name(row, 'buyUM')
                ET.SubElement(article, 'netCost').text = get_name(row, 'netCost')
                ET.SubElement(article, 'selUm').text = get_name(row, 'selUm')
                ET.SubElement(article, 'extendedCost').text = get_name(row, 'extendedCost')
                ET.SubElement(article, 'detailStyle').text = get_name(row, 'detailStyle')
                ET.SubElement(article, 'styleDescription').text = get_name(row, 'styleDescription')
                ET.SubElement(article, 'status').text = get_name(row, 'status')
                ET.SubElement(article, 'extendedRetail').text = get_name(row, 'extendedRetail')
                ET.SubElement(article, 'locationCode').text = get_name(row, 'locationCode')
                ET.SubElement(article, 'skuDiscount').text = get_name(row, 'skuDiscount')
                ET.SubElement(article, 'vendorDiscount').text = get_name(row, 'vendorDiscount')
                ET.SubElement(article, 'totalPOQuantity').text = get_name(row, 'totalPOQuantity')
                ET.SubElement(article, 'lineNumber').text = get_name(row, 'lineNumber')
                ET.SubElement(article, 'poTag').text = ''
                ET.SubElement(article, 'poTag').text = ''

            # Footer
            footer = ET.SubElement(document, 'footer')
            ET.SubElement(footer, 'totalmsg').text = totalmsg
            ET.SubElement(footer, 'poCost').text = poCost
            ET.SubElement(footer, 'poRetail').text = poRetail
            ET.SubElement(footer, 'discount1').text = discount1
            ET.SubElement(footer, 'discount2').text = discount2
            ET.SubElement(footer, 'note1').text = note1
            ET.SubElement(footer, 'note2').text = note2
            ET.SubElement(footer, 'receiverNote1').text = receiverNote1
            ET.SubElement(footer, 'orderedBy').text = orderedBy
            ET.SubElement(footer, 'approvedBy').text = approvedBy
            ET.SubElement(footer, 'verifiedBy').text = VerifiedBy
            ET.SubElement(footer, 'Receivedby').text = Receivedby
            dateReceived = transformDateSlashes(dateReceived)
            ET.SubElement(footer, 'dateReceived').text = dateReceived
            ET.SubElement(footer, 'invNo').text = invNo
            ET.SubElement(footer, 'referenceNumber').text = referenceNumber

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        print(e)
        return failed_conversion_message(e)


async def xml_file(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        for row in root.findall('row'):
            key = (
                get_name(row, 'poNumber'),
                get_name(row, 'location'),
                get_name(row, 'company'),
                get_name(row, 'dateEntry'),
                get_name(row, 'dateReceipt'),
                get_name(row, 'poCost'),
                get_name(row, 'title'),
                get_name(row, 'note1'),
                get_name(row, 'vendorName')
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (poNumber, location, company, dateEntry, dateReceipt, poCost, title, note1,
             vendorName), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')
            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'location').text = location
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'company').text = company
            ET.SubElement(header, 'dateEntry').text = dateEntry
            ET.SubElement(header, 'dateReceipt').text = dateReceipt
            ET.SubElement(header, 'poCost').text = poCost
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification, 'Remarks').text = get_name(row, 'note1')

            # Body
            body = ET.SubElement(document, 'body')

            for row in rows:
                article = ET.SubElement(body, 'article')
                ET.SubElement(article, 'lineNumber').text = get_name(row, 'lineNumber')
                ET.SubElement(article, 'SKU').text = get_name(row, 'SKU')
                ET.SubElement(article, 'skuDescription').text = get_name(row, 'skuDescription')
                ET.SubElement(article, 'buyQuantity').text = get_name(row, 'buyQuantity')
                ET.SubElement(article, 'buyCost').text = get_name(row, 'buyCost')
                ET.SubElement(article, 'selUm').text = get_name(row, 'selUm')

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        # writable file
        # ET.ElementTree(xml_root).write(output_file, encoding="utf-8", xml_declaration=True)
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"Converted file saved:\n{output_file}", xml_content)
    except Exception as e:
        return failed_conversion_message(e)
