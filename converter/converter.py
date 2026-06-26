import csv
from email import header
import os
import re
import traceback
import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal
from io import BytesIO
from io import StringIO
from zipfile import ZipFile
import zipfile
import pprint
import pandas as pd
from dotenv import load_dotenv

from converter.customers_map import SUPER_8, EVER_PLUS_STORES, WALTERMART_STORES, SM_STORES, ULTRAMEGA_STORES, SUY_SING_STORES
from converter.original_price import EVER_ITEMS, PUREGOLD_ITEMS, SUPER8_ITEMS, ULTRAMEGA_ITEMS, WALTERMART_ITEMS, \
    SHOPEE_PRICE, LAZADA_PRICE, TIKTOK_PRICE, SUY_SING_PRICE, SM_PRICE, ALFAMART_PRICE
from converter.sku import EVER_SKU, SHOPEE_PRODUCTS, LAZADA_PRODUCTS, TIKTOK_PRODUCTS, SUY_SING_PRODUCTS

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
    if isinstance(val, (int, float)):
        return float(val)
    return float(val.replace(",", "").strip())


def setSubElement(parentElement, tagName, setValue):
    ET.SubElement(parentElement, tagName).text = str(setValue or '')


async def get_excel_file(file_name, skip_rows=0):
    file_name.file.seek(0)
    return pd.read_excel(BytesIO(await file_name.read()), header=0, skiprows=skip_rows, dtype=str)


def getName(row, name):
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


async def tiktok_excel_to_xml(selected_file):
    try:
        po_groups = {}
        excelTiktokFile = await get_excel_file(selected_file, [1]);
        excelTiktokFile.columns = (
            excelTiktokFile.columns
            .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
        )

        xmlTiktok = excelTiktokFile.to_xml(index=False)
        parsedTiktok = ET.fromstring(xmlTiktok)

        for row in parsedTiktok.findall('row'):
            key = (
                getName(row, 'OrderID'),
                getName(row, 'Recipient'),
                getName(row, 'CreatedTime')
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (OrderId, Recipient, CreatedTime), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber', OrderId)
            setSubElement(header, 'customerName', str('GOLD LABEL ONLINE MARKETING'))
            setSubElement(header, 'cardcode', str('C21-00948'))
            dt = transformDateTime(CreatedTime)
            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            setSubElement(importantNotification, 'Remarks', 'TK' + ' - ' + OrderId)

            # Body
            body = ET.SubElement(document, 'body')
            OrderAmount = 0
            for row in rows:
                article = ET.SubElement(body, 'article')
                setSubElement(article, 'sku', TIKTOK_PRODUCTS.get(getName(row, 'ProductName'), "UNKNOWN"))
                setSubElement(article, 'skuDescription', getName(row, 'ProductName'))
                setSubElement(article, 'buyQuantity', str(getName(row, 'Quantity')))
                setSubElement(article, 'buyCost', str(TIKTOK_PRICE.get(getName(row, 'ProductName'), 0)))
                setSubElement(article, 'buyUM', 'PCS')
                OrderAmount += TIKTOK_PRICE.get(getName(row, 'ProductName'), 0) * float(getName(row, 'Quantity'))

            setSubElement(footer, 'poCost', OrderAmount)

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)

async def lazada_to_xml(selected_file):
    try:
        file = await get_excel_file(selected_file)
        xmlFile = file.to_xml(index=False)
        parsedFile = ET.fromstring(xmlFile)

        po_groups = {}

        for row in parsedFile.findall('row'):
            key = (
                getName(row, 'orderNumber'),
                'C23-01821',
                'LZ - ABCD 1',
                getName(row, 'createTime'),
                getName(row, 'shippingName')
            )

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (orderNumber, customerCode, customerName, createTime, username), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber', orderNumber)
            setSubElement(header, 'cardcode', customerCode)
            setSubElement(header, 'CompanyName', customerName)
            dt = transformDateTime2(createTime)
            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'ecommerce_sold_to', username)

            document_total = 0.00

            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            setSubElement(importantNotification, 'Remarks', "LZ - " + str(orderNumber))

            # Body
            body = ET.SubElement(document, 'body')

            po_child_group = {}
            article_nodes = {}

            for row in rows:
                name = getName(row, 'itemName')
                sku = LAZADA_PRODUCTS.get(name, "UNKNOWN")

                unit_price = LAZADA_PRICE.get(name, 0)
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

                setSubElement(article, 'sku', sku)
                setSubElement(article, 'skuDescription', name)
                setSubElement(article, 'buyQuantity', '1')
                setSubElement(article, 'buyCost', str(po_child_group[key]["price"]))
                setSubElement(article, 'Uom', 'PCS')

            setSubElement(footer, 'poCost', str(round(document_total, 2)))

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)

async def shopee_to_xml(selected_file):
    try:
        po_groups = {}
        file = await get_excel_file(selected_file)
        file.columns = (
            file.columns
            .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
        )
        xmlFile = file.to_xml(index=False)
        parsedFile = ET.fromstring(xmlFile)
        for row in parsedFile.findall('row'):
            key = (
                getName(row, 'OrderID'),
                'C23-01822',
                'SH - ABCD 2',
                getName(row, 'OrderCreationDate'),
                getName(row, 'UsernameBuyer'),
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

            # Header
            rows = doc_data['rows']
            customer_code = doc_data['customer_code']
            customer_name = doc_data['customer_name']
            date_created = doc_data['date_created']
            username = doc_data['username']

            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber', document_no)
            setSubElement(header, 'cardcode', customer_code)
            setSubElement(header, 'CompanyName', customer_name)
            setSubElement(header, 'ecommerce_sold_to', username)

            dt = transformDateTime3(date_created)

            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')

            setSubElement(
                importantNotification,
                'Remarks',
                'Shopee - ' + str(document_no)
            )

            body = ET.SubElement(document, 'body')

            total_pocost = 0

            for row in rows:
                price = float(
                    SHOPEE_PRICE.get(
                        getName(row, 'ProductName'),
                        0
                    )
                )

                qty = float(getName(row, 'Quantity'))

                article = ET.SubElement(body, 'article')

                setSubElement(
                    article,
                    'sku',
                    SHOPEE_PRODUCTS.get(
                        getName(row, 'ProductName'),
                        'UNKNOWN PRODUCT'
                    )
                )

                setSubElement(article, 'skuDescription', getName(row, 'ProductName'))
                setSubElement(article, 'buyQuantity', str(qty))
                setSubElement(article, 'buyCost', str(price))
                setSubElement(article, 'Uom', 'PCS')

                setSubElement(
                    article,
                    'LessVoucher',
                    str(getName(row, 'ShopeeVoucherPHP'))
                )

                total_pocost += qty * price

            setSubElement(footer, 'poCost', str(round(total_pocost, 2)))
        return success_response(selected_file, xml_root)
    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)

async def lazada_sales_to_xml(selected_file):
    try:
        file = await get_excel_file(selected_file)
        xmlFile = file.to_xml(index=False)
        parsedFile = ET.fromstring(xmlFile)

        po_groups = {}

        for row in parsedFile.findall('row'):
            key = (
                getName(row, 'orderNumber'),
                'C23-01821',
                'LZ - ABCD 1',
                getName(row, 'createTime'),
                getName(row, 'shippingName')
            )

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (orderNumber, customerCode, customerName, createTime, username), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber', orderNumber)
            setSubElement(header, 'cardcode', customerCode)
            setSubElement(header, 'CompanyName', customerName)
            dt = transformDateTime2(createTime)
            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'ecommerce_sold_to', username)

            document_total = 0.00

            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            setSubElement(importantNotification, 'Remarks', "LZ - " + str(orderNumber))

            # Body
            body = ET.SubElement(document, 'body')

            po_child_group = {}
            article_nodes = {}

            for row in rows:
                name = getName(row, 'itemName')
                sku = LAZADA_PRODUCTS.get(name, "UNKNOWN")

                unit_price = LAZADA_PRICE_SALES.get(name, 0)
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

                setSubElement(article, 'sku', sku)
                setSubElement(article, 'skuDescription', name)
                setSubElement(article, 'buyQuantity', '1')
                setSubElement(article, 'buyCost', str(po_child_group[key]["price"]))
                setSubElement(article, 'Uom', 'PCS')

            setSubElement(footer, 'poCost', str(round(document_total, 2)))

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)

async def shopee_sales_to_xml(selected_file):
    try:
        po_groups = {}
        file = await get_excel_file(selected_file)
        file.columns = (
            file.columns
            .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
        )
        xmlFile = file.to_xml(index=False)
        parsedFile = ET.fromstring(xmlFile)
        for row in parsedFile.findall('row'):
            key = (
                getName(row, 'OrderID'),
                'C23-01822',
                'SH - ABCD 2',
                getName(row, 'OrderCreationDate'),
                getName(row, 'UsernameBuyer'),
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

            # Header
            rows = doc_data['rows']
            customer_code = doc_data['customer_code']
            customer_name = doc_data['customer_name']
            date_created = doc_data['date_created']
            username = doc_data['username']

            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber', document_no)
            setSubElement(header, 'cardcode', customer_code)
            setSubElement(header, 'CompanyName', customer_name)
            setSubElement(header, 'ecommerce_sold_to', username)

            dt = transformDateTime3(date_created)

            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')

            setSubElement(
                importantNotification,
                'Remarks',
                'Shopee - ' + str(document_no)
            )

            body = ET.SubElement(document, 'body')

            total_pocost = 0

            for row in rows:
                price = float(
                    SHOPEE_PRICE_SALES.get(
                        getName(row, 'ProductName'),
                        0
                    )
                )

                qty = float(getName(row, 'Quantity'))

                article = ET.SubElement(body, 'article')

                setSubElement(
                    article,
                    'sku',
                    SHOPEE_PRODUCTS.get(
                        getName(row, 'ProductName'),
                        'UNKNOWN PRODUCT'
                    )
                )

                setSubElement(article, 'skuDescription', getName(row, 'ProductName'))
                setSubElement(article, 'buyQuantity', str(qty))
                setSubElement(article, 'buyCost', str(price))
                setSubElement(article, 'Uom', 'PCS')

                setSubElement(
                    article,
                    'LessVoucher',
                    str(getName(row, 'ShopeeVoucherPHP'))
                )

                total_pocost += qty * price

            setSubElement(footer, 'poCost', str(round(total_pocost, 2)))
        return success_response(selected_file, xml_root)
    except Exception as e:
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
            if getName(row, 'index') == '0':
                date = getName(row, 'Site')
                continue

            else:
                idx = getName(row, 'PurchDoc')
                if not idx or str(idx).strip() == "":
                    continue

                Location = getName(row, 'Location')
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
                    getName(row, 'PurchDoc'),
                    getName(row, 'Location'),
                    getName(row, 'ToBeInv')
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
                netprice = getName(row, 'Netprice')
                if netprice:
                    calculated_po_cost += float(netprice)

            document = ET.SubElement(xml_root, 'document')

            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber',
                          Site)
            setSubElement(header, 'cardcode', cardcode)
            setSubElement(header, 'CompanyName', CompanyName)
            dt = transformDateTime4(DocDate)
            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))

            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            setSubElement(importantNotification, 'Remarks', 'Ever - ' + str(Site))

            new_po_cost = 0
            discount = 0
            body = ET.SubElement(document, 'body')
            for row in rows:
                article = ET.SubElement(body, 'article')
                sku = getName(row, 'Article')

                for key, value in EVER_ITEMS.items():
                    if sku in key:
                        orig_cost = (to_float(value.get('unit_price', '0')) * to_float(getName(row, 'Quantity')))
                        discount = orig_cost * to_float(value.get('regular_discount', '0'))
                        new_po_cost += orig_cost
                        setSubElement(article, 'sku', value.get('platform_item_code', ''))
                        setSubElement(article, 'skuDescription', value.get('platform_item_name', ''))
                        setSubElement(article, 'buyQuantity', getName(row, 'Quantity'))
                        setSubElement(article, 'buyCost', value.get('unit_price', '0'))
                        setSubElement(article, 'discountRemarks', value.get('regular_discount_remarks', ''))
                        break

                setSubElement(article, 'Uom', 'PCS')
                setSubElement(article, 'discount', discount)

            setSubElement(footer, 'poCost', str(new_po_cost))

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)


def setSubElement(parent, tag, text):
    """Helper to create sub-elements cleanly"""
    elem = ET.SubElement(parent, tag)
    elem.text = str(text) if text is not None else ""


def setSubElement(parent, tag, text):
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

                setSubElement(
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
                            setSubElement(article, 'lineNumber', line_no)
                            setSubElement(article, 'sku', value.get('platform_item_code', ''))
                            setSubElement(article, 'description', value.get('platform_item_name', ''))
                            setSubElement(article, 'qty', qty)
                            setSubElement(article, 'buyCost', value.get('unit_price', ''))
                            setSubElement(article, 'discount', value.get('regular_discount_remarks', ''))
                            setSubElement(article, 'buyUM', sku_description.get('buyUM', ''))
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
                setSubElement(importantNotification, 'Remarks', remarks_str)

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
                    setSubElement(article, 'lineNumber', line_number)
                    setSubElement(article, 'sku', product_data.get('platform_item_code', ''))
                    setSubElement(article, 'description', product_data.get('platform_item_name', ''))
                    setSubElement(article, 'qty', f"{qty.rstrip('0').rstrip('.')}")
                    setSubElement(article, 'discount', product_data.get('regular_discount_remarks', ''))
                    setSubElement(article, 'buyUM', uom)
                    setSubElement(article, 'buyCost', product_data.get('unit_price', '').replace(',', ''))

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
                        header_csv["cardcode"] = SUPER_8.get(value).get('cardcode', 'n/a')
                        header_csv["cardname"] = SUPER_8.get(value).get('cardname', 'n/a')
                        header_csv["shipToCode"] = SUPER_8.get(value).get('address', 'n/a')
                        break

                    header_csv[key] = value

            # SAFE HEADER ACCESS
            po_no = header_csv.get("PO No.", "")
            cardcode = header_csv.get("cardcode", "")
            cardname = header_csv.get("cardname", "")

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
            ET.SubElement(header, "address").text = header_csv.get("Destination Address", "")

            # FOOTER
            footer = ET.SubElement(document, "footer")
            imp = ET.SubElement(footer, "ImportantNotification")

            def s(val):
                return "" if val is None else str(val)

            ET.SubElement(imp, 'Remarks').text = (
                    f'PO# ' + s(header_csv.get('PO No.')) + " - " + s(header_csv.get('Sender')) + " " + s(
                header_csv.get('Destination Name')) + ' \n' +
                    f'CANCEL DATE: ' + str(cancelled_date)
            )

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

            for idx, row in df.iterrows():
                article = ET.SubElement(body, "article")

                qty = row.get("Quantity", 0)
                price_raw = str(row.get("List Price", "0")).replace(",", "")

                try:
                    price = Decimal(price_raw)
                except:
                    price = Decimal("0")
                sku_description = str(row.get("Item Desciption", "")).strip()
                unit = str(row.get("Unit", "")).lower()
                sel_um = "PCS" if unit == "cs" else unit.upper()

                for key, value in SUPER8_ITEMS.items():
                    if key in sku_description:
                        idx = int(idx) + 1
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
                getName(row, 'PONumber'),
                getName(row, 'CompanyName'),
                getName(row, 'DateEntry'),
                getName(row, 'DateReceipt'),
                getName(row, 'ImportantRemarks'),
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
            total_amount = sum(float(getName(r, 'TotalAmount')) for r in rows)
            ET.SubElement(header, 'poCost').text = f"{total_amount:.2f}"

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification, 'Remarks').text = 'Alfamart - ' + poNumber

            # Body
            body = ET.SubElement(document, 'body')

            for row in rows:
                article = ET.SubElement(body, 'article')
                ET.SubElement(article, 'SKU').text = getName(row, 'SKUMatCode')
                ET.SubElement(article, 'skuDescription').text = getName(row, 'Description')
                ET.SubElement(article, 'buyQuantity').text = getName(row, 'BuyQty')
                ET.SubElement(article, 'buyCost').text = getName(row, 'BuyCost')
                ET.SubElement(article, 'selUm').text = getName(row, 'BuyUM')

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
                getName(row, 'PONumber'),
                getName(row, 'CompanyName'),
                getName(row, 'DateEntry'),
                getName(row, 'DateReceipt'),
                getName(row, 'ImportantRemarks'),
                getName(row, 'SiteCode'),
                getName(row, 'SiteName'),
                getName(row, 'DateCancel')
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

                sku_at_adre = getName(row, 'SKUMatCode')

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
                        * float(getName(row, 'BuyQty'))
                )

                ET.SubElement(article, 'SKU').text = sku.get('platform_item_code')
                ET.SubElement(article, 'skuDescription').text = sku.get('platform_item_name')
                ET.SubElement(article, 'buyQuantity').text = getName(row, 'BuyQty')
                ET.SubElement(article, 'buyCost').text = sku.get('unit_price')
                ET.SubElement(article, 'selUm').text = getName(row, 'BuyUM')
                ET.SubElement(article, 'ugpentry').text = (
                    '3' if getName(row, 'BuyUM') == 'PCS' else '8'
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


async def sm_v2_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        for row in root.findall('row'):
            key = (
                getName(row, 'DocumentType'),
                getName(row, 'CompanyName'),
                getName(row, 'PostDate'),
                getName(row, 'PostTime'),
                getName(row, 'VendorName'),
                getName(row, 'VendorCode'),
                getName(row, 'TermsDiscount'),
                getName(row, 'SiteCode'),
                getName(row, 'SiteName'),
                getName(row, 'SiteAddress'),
                getName(row, 'SiteTIN'),
                getName(row, 'DocumentNumber'),
                getName(row, 'DateEntry'),
                getName(row, 'DateCancel'),
                getName(row, 'DateReceipt'),
                getName(row, 'DeliveryMessage'),
                getName(row, 'TotalAmount'),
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

        for row in root.findall('row'):
            key = (
                getName(row, 'DocumentNumber'),
                getName(row, 'SiteCode'),
                getName(row, 'SiteName'),
                getName(row, 'DateEntry'),
                getName(row, 'DateReceipt'),
                getName(row, 'TotalAmount'),
                getName(row, 'DeliveryMessage'),
                getName(row, 'DateCancel'),
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (poNumber, cardcode, cardname, dateEntry, dateReceipt, poCost, comment,
             dateCancel), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')
            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'cardcode').text = cardcode
            ET.SubElement(header, 'cardname').text = cardname
            ET.SubElement(header, 'dateReceipt').text = dateEntry
            ET.SubElement(header, 'dateDelivery').text = dateReceipt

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

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')

            ET.SubElement(importantNotification,
                          'Remarks').text = f"PO# {poNumber} SM - {cardname} \n CANCEL DATE: {dateCancel}"

            # Body
            body = ET.SubElement(document, 'body')

            total = 0

            ET.SubElement(header, 'Warehouse').text = warehouse
            ET.SubElement(header, 'ShipToCode').text = SiteName.upper()

            body = ET.SubElement(document, 'body')

            LineNumber = 0

            aggregated_items = {}

            for row in rows:
                sku_key = getName(row, 'SKUMatCode')
                product_data = SM_PRICE.get(sku_key)

                if not product_data:
                    print(f"Warning: SKU {sku_key} not found in SM Items")
                    continue

                try:
                    qty = float(getName(row, 'BuyQty') or 0)
                except ValueError:
                    qty = 0

                if sku_key in aggregated_items:
                    continue
                    # aggregated_items[sku_key]['total_qty'] += qty
                else:
                    aggregated_items[sku_key] = {
                        'total_qty': qty,
                        'platform_item_code': product_data['platform_item_code'],
                        'platform_item_name': product_data['platform_item_name'],
                        'unit_price': float(str(product_data['unit_price']).replace(',', '')),
                        'display_price': product_data['unit_price'],
                        'discount': product_data['regular_discount'],
                        'discount_remarks': product_data['regular_discount_remarks'],
                        'BuyUM': getName(row, 'BuyUM'),
                        'UPC': getName(row, 'UPC'),
                        'Package': getName(row, 'Package'),
                        'SellUM': getName(row, 'SellUM')
                    }


            for sku_key, item in aggregated_items.items():
                sku = getName(row, 'SKUMatCode')
                article = ET.SubElement(body, 'article')
                total += item_total_price

                LineNumber += 1
                ET.SubElement(article, 'qty').text = getName(row, 'BuyQty')
                ET.SubElement(article, 'uom').text = 'PCS'
                ET.SubElement(article, 'discount2').text = getName(row, 'Discount2')

                if sku in SM_PRICE:
                    sm_data = SM_PRICE[sku]
                    ET.SubElement(article, 'SKU').text = sm_data['platform_item_code']
                    ET.SubElement(article, 'skuDescription').text = sm_data['platform_item_name']
                    ET.SubElement(article, 'price').text = sm_data['unit_price']
                    ET.SubElement(article, 'discount1').text = sm_data['regular_discount_remarks']
                    total += float(sm_data['unit_price'].replace(',', '')) * float(getName(row, 'BuyQty'))

            ET.SubElement(footer, 'poCost').text = str(total)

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
                getName(row, 'buisnessName'),
                getName(row, 'title'),
                getName(row, 'date'),
                getName(row, 'vendorCode'),
                getName(row, 'vendorName'),
                getName(row, 'receiptDate'),
                getName(row, 'TermsandDiscount'),
                getName(row, 'SiteCode'),
                getName(row, 'SiteName'),
                getName(row, 'ShipTo'),
                getName(row, 'GRNumber'),
                getName(row, 'PONumber'),
                getName(row, 'CancelDate'),
                getName(row, 'Totalarticles'),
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
                ET.SubElement(article, 'ArticleNumber').text = getName(row, 'ArticleNumber')
                ET.SubElement(article, 'ArticleDescription').text = getName(row, 'ArticleDescription')
                ET.SubElement(article, 'UPC').text = getName(row, 'UPC')
                ET.SubElement(article, 'UOM').text = getName(row, 'UOM')
                ET.SubElement(article, 'ReceivedQty').text = getName(row, 'ReceivedQty')

            # Footer
            ET.SubElement(document, 'ImportantRemarks').text = getName(row, 'ImportantRemarks')

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        return failed_conversion_message(e)


# sap
async def sm_v1_sap_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()
        po_groups = {}

        for row in root.findall('row'):
            key = (
                getName(row, 'DocumentType'),
                getName(row, 'CompanyName'),
                getName(row, 'PostDate'),
                getName(row, 'PostTime'),
                getName(row, 'VendorName'),
                getName(row, 'VendorCode'),
                getName(row, 'TermsDiscount'),
                getName(row, 'SiteCode'),
                getName(row, 'SiteName'),
                getName(row, 'SiteAddress'),
                getName(row, 'SiteTIN'),
                getName(row, 'DocumentNumber'),
                getName(row, 'DateEntry'),
                getName(row, 'DateCancel'),
                getName(row, 'DateReceipt'),
                getName(row, 'DeliveryMessage'),
                getName(row, 'TotalAmount'),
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
                sku_key = getName(row, 'SKUMatCode')
                product_data = SM_PRICE.get(sku_key)

                if not product_data:
                    print(f"Warning: SKU {sku_key} not found in SM Items")
                    continue

                try:
                    qty = float(getName(row, 'BuyQty') or 0)
                except ValueError:
                    qty = 0

                if sku_key in aggregated_items:
                    continue
                    # aggregated_items[sku_key]['total_qty'] += qty
                else:
                    aggregated_items[sku_key] = {
                        'total_qty': qty,
                        'platform_item_code': product_data['platform_item_code'],
                        'platform_item_name': product_data['platform_item_name'],
                        'unit_price': float(str(product_data['unit_price']).replace(',', '')),
                        'display_price': product_data['unit_price'],
                        'discount': product_data['regular_discount'],
                        'discount_remarks': product_data['regular_discount_remarks'],
                        'BuyUM': getName(row, 'BuyUM'),
                        'UPC': getName(row, 'UPC'),
                        'Package': getName(row, 'Package'),
                        'SellUM': getName(row, 'SellUM')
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
                getName(row, 'DocumentType'),
                getName(row, 'CompanyName'),
                getName(row, 'PostDate'),
                getName(row, 'PostTime'),
                getName(row, 'VendorName'),
                getName(row, 'VendorCode'),
                getName(row, 'TermsDiscount'),
                getName(row, 'SiteCode'),
                getName(row, 'SiteName'),
                getName(row, 'SiteAddress'),
                getName(row, 'SiteTIN'),
                getName(row, 'DocumentNumber'),
                getName(row, 'DateEntry'),
                getName(row, 'DateCancel'),
                getName(row, 'DateReceipt'),
                getName(row, 'DiscountMessage'),
                getName(row, 'DeliveryMessage'),
                getName(row, 'TotalAmount'),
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
                ET.SubElement(article, 'SKUMatCode').text = getName(row, 'SKUMatCode')

                ArticleDescription = ET.SubElement(article, 'ArticleDescription')
                ET.SubElement(ArticleDescription, 'Description').text = getName(row, 'Description')
                ET.SubElement(ArticleDescription, 'Discount').text = getName(row, 'Discount1')
                ET.SubElement(article, 'UPC').text = getName(row, 'UPC')
                ET.SubElement(article, 'BuyQty').text = getName(row, 'BuyQty')
                ET.SubElement(article, 'BuyCost').text = getName(row, 'BuyCost')
                ET.SubElement(article, 'BuyUM').text = getName(row, 'BuyUM')
                ET.SubElement(article, 'Package').text = getName(row, 'Package')
                ET.SubElement(article, 'SellUM').text = getName(row, 'SellUM')

            # Footer
            footer = ET.SubElement(document, 'footer')
            ET.SubElement(footer, 'TotalAmount').text = ''
            ET.SubElement(footer, 'TotalAmount').text = TotalAmount
            ET.SubElement(footer, 'ImportantNotification').text = getName(row, 'ImportantNotification')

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

                po_number = getName(xml_row, "poNumber")

                if po_number not in po_groups:
                    po_groups[po_number] = []

                po_groups[po_number].append(xml_row)

        def sort_key(item):

            _, rows = item

            first_row = rows[0]

            location = getName(first_row, "location").upper()

            date_str = getName(first_row, "dateReceipt")

            vendor_name = getName(first_row, "vendorName").upper()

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
                    getName(first_row, "company")
                    .replace(",", "")
                    + " - "
                    + getName(first_row, "location")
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
                getName(first_row, "dateEntry")
            )

            delivery_date = transformDateSlashes(
                getName(first_row, "dateReceipt")
            )

            cancel_date = transformDateSlashes(
                getName(first_row, "dateCancel")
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

                sku = getName(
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
                    getName(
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
                ).text = getName(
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
                ).text = getName(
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
                ).text = getName(
                    xml_row,
                    "selUm"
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
                getName(row, 'title'),
                getName(row, 'systemdate'),
                getName(row, 'systemtime'),
                getName(row, 'vendorName'),
                getName(row, 'company'),
                getName(row, 'departmentName'),
                getName(row, 'poNumber'),
                getName(row, 'vendorCode'),
                getName(row, 'location'),
                getName(row, 'poDepartment'),
                getName(row, 'poSubDepartment'),
                getName(row, 'dateEntry'),
                getName(row, 'typeOfTag'),
                getName(row, 'OrderType'),
                getName(row, 'dateReceipt'),
                getName(row, 'dateCancel'),
                getName(row, 'totalmsg'),
                getName(row, 'poCost'),
                getName(row, 'poRetail'),
                getName(row, 'discount1'),
                getName(row, 'discount2'),
                getName(row, 'note1'),
                getName(row, 'note2'),
                getName(row, 'receiverNote1'),
                getName(row, 'orderedBy'),
                getName(row, 'approvedBy'),
                getName(row, 'VerifiedBy'),
                getName(row, 'Receivedby'),
                getName(row, 'dateReceived'),
                getName(row, 'invNo'),
                getName(row, 'referenceNumber'),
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
                ET.SubElement(article, 'poDepartment').text = getName(row, 'poDepartment')
                ET.SubElement(article, 'skuClass').text = getName(row, 'skuClass')
                ET.SubElement(article, 'skuSubClass').text = getName(row, 'skuSubClass')
                ET.SubElement(article, 'sku').text = getName(row, 'SKU')
                ET.SubElement(article, 'skuDescription').text = getName(row, 'skuDescription')
                ET.SubElement(article, 'vendorPartNumber').text = getName(row, 'vendorPartNumber')
                ET.SubElement(article, 'upc').text = getName(row, 'upc')
                ET.SubElement(article, 'buyQuantity').text = getName(row, 'buyQuantity')
                ET.SubElement(article, 'buyCost').text = getName(row, 'buyCost')
                ET.SubElement(article, 'netBuyCost').text = getName(row, 'netBuyCost')
                ET.SubElement(article, 'buyUM').text = getName(row, 'buyUM')
                ET.SubElement(article, 'netCost').text = getName(row, 'netCost')
                ET.SubElement(article, 'selUm').text = getName(row, 'selUm')
                ET.SubElement(article, 'extendedCost').text = getName(row, 'extendedCost')
                ET.SubElement(article, 'detailStyle').text = getName(row, 'detailStyle')
                ET.SubElement(article, 'styleDescription').text = getName(row, 'styleDescription')
                ET.SubElement(article, 'status').text = getName(row, 'status')
                ET.SubElement(article, 'extendedRetail').text = getName(row, 'extendedRetail')
                ET.SubElement(article, 'locationCode').text = getName(row, 'locationCode')
                ET.SubElement(article, 'skuDiscount').text = getName(row, 'skuDiscount')
                ET.SubElement(article, 'vendorDiscount').text = getName(row, 'vendorDiscount')
                ET.SubElement(article, 'totalPOQuantity').text = getName(row, 'totalPOQuantity')
                ET.SubElement(article, 'lineNumber').text = getName(row, 'lineNumber')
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
                getName(row, 'poNumber'),
                getName(row, 'location'),
                getName(row, 'company'),
                getName(row, 'dateEntry'),
                getName(row, 'dateReceipt'),
                getName(row, 'poCost'),
                getName(row, 'title'),
                getName(row, 'note1'),
                getName(row, 'vendorName')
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
            ET.SubElement(importantNotification, 'Remarks').text = getName(row, 'note1')

            # Body
            body = ET.SubElement(document, 'body')

            for row in rows:
                article = ET.SubElement(body, 'article')
                ET.SubElement(article, 'lineNumber').text = getName(row, 'lineNumber')
                ET.SubElement(article, 'SKU').text = getName(row, 'SKU')
                ET.SubElement(article, 'skuDescription').text = getName(row, 'skuDescription')
                ET.SubElement(article, 'buyQuantity').text = getName(row, 'buyQuantity')
                ET.SubElement(article, 'buyCost').text = getName(row, 'buyCost')
                ET.SubElement(article, 'selUm').text = getName(row, 'selUm')

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        # writable file
        # ET.ElementTree(xml_root).write(output_file, encoding="utf-8", xml_declaration=True)
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return ("Success", f"Converted file saved:\n{output_file}", xml_content)
    except Exception as e:
        return failed_conversion_message(e)
