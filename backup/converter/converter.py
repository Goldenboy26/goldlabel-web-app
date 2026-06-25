import csv
import os
import re
import traceback
import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal
from io import BytesIO
from io import StringIO
from zipfile import ZipFile

import pandas as pd
from dotenv import load_dotenv

from converter.customers_map import SUPER_8, EVER_PLUS_STORES, WALTERMART_STORES
from converter.original_price import EVER_ITEMS, WALTERMART_ITEMS
from converter.sku import EVER_SKU, SHOPEE_PRODUCTS, LAZADA_PRODUCTS, TIKTOK_PRODUCTS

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
    ET.SubElement(parentElement, tagName).text = setValue

async def get_excel_file(file_name, skip_rows = 0):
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
    return("Success", f"Converted file saved:\n{output_file}", xml_content)

def failed_conversion_message(e):
    if DEBUGGING:
        return ("Error", f"Conversion failed!", None)
    else:
        return ("Error", f"Conversion failed: {e}", None)

# Platforms
async def tiktok_excel_to_xml(selected_file):
    try:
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
                getName(row, 'CreatedTime'),
                getName(row, 'OrderAmount')
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (OrderId, Recipient, CreatedTime, OrderAmount), rows in po_groups.items():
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
            setSubElement(footer, 'poCost', OrderAmount)
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            setSubElement(importantNotification, 'Remarks',  'Tiktok' + ' - ' + OrderId)

            # Body
            body = ET.SubElement(document, 'body')
            
            for row in rows:
                article = ET.SubElement(body, 'article')
                setSubElement(article, 'sku', TIKTOK_PRODUCTS.get(getName(row, 'ProductName'), "UNKNOWN"))
                setSubElement(article, 'skuDescription', getName(row, 'ProductName'))
                setSubElement(article, 'buyQuantity', getName(row, 'Quantity'))
                setSubElement(article, 'buyCost', getName(row, 'SKUUnitOriginalPrice'))
                setSubElement(article, 'buyUM', 'PCS')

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
                getName(row, 'createTime')
            )

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (orderNumber, customerCode, customerName, createTime), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber', orderNumber)
            setSubElement(header, 'cardcode', customerCode)
            setSubElement(header, 'CompanyName', customerName)
            dt = transformDateTime2(createTime)
            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))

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

                unit_price = getName(row, 'unitPrice')
                key = (sku, name)

                if key not in po_child_group:
                    po_child_group[key] = {"qty": 0, "total_price": 0.00}

                po_child_group[key]["qty"] += 1

                price_float = float(unit_price or 0)
                po_child_group[key]["total_price"] += price_float

                document_total += price_float

                if key in article_nodes:
                    article = article_nodes[key]
                    article.find("buyQuantity").text = str(po_child_group[key]["qty"])
                    article.find("buyCost").text = str(round(po_child_group[key]["total_price"], 2))
                    continue

                article = ET.SubElement(body, 'article')
                article_nodes[key] = article

                setSubElement(article, 'sku', sku)
                setSubElement(article, 'skuDescription', name)
                setSubElement(article, 'buyQuantity', "1")
                setSubElement(article, 'buyCost', str(unit_price))
                setSubElement(article, 'Uom', 'PCS')

            setSubElement(footer, 'poCost', str(round(document_total, 2)))

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)


async def shopee_to_xml(selected_file):
    try:
        file = await get_excel_file(selected_file);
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
                getName(row, 'ProductSubtotal')
            )

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element('xml')

        for (OrderId, customerCode, customerName, OrderCreationDate, ProductSubtotal), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')
            
            # Header
            header = ET.SubElement(document, 'header')
            setSubElement(header, 'documentNumber', OrderId)
            setSubElement(header, 'cardcode', customerCode)
            setSubElement(header, 'CompanyName', customerName)
            dt = transformDateTime3(OrderCreationDate)
            setSubElement(header, 'dateEntry', dt.strftime("%Y-%m-%d"))
            setSubElement(header, 'dateReceipt', dt.strftime("%Y-%m-%d"))
            
            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            setSubElement(importantNotification, 'Remarks', 'Shopee - ' + str(OrderId))
            setSubElement(footer, 'poCost', ProductSubtotal)

            # Body
            body = ET.SubElement(document, 'body')

            for row in rows:
                article = ET.SubElement(body, 'article')
                setSubElement(article, 'sku', SHOPEE_PRODUCTS[getName(row, 'ProductName')])
                setSubElement(article, 'skuDescription', getName(row, 'ProductName'))
                setSubElement(article, 'buyQuantity', getName(row, 'Quantity'))
                setSubElement(article, 'buyCost', getName(row, 'OriginalPrice'))
                setSubElement(article, 'Uom', 'PCS')
                setSubElement(article, 'LessVoucher', str(getName(row, 'ShopeeVoucherPHP')))
        
        return success_response(selected_file, xml_root)
    except Exception as e:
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

                # header
                for elem in rootElem:
                    tag_name = elem.tag.split('}')[-1]

                    if tag_name == 'lineItems':
                        continue

                    if len(elem):
                        headers[tag_name] = elem_to_dict(elem)
                    else:
                        headers[tag_name] = elem.text.strip() if elem.text else ""

                # body
                for lineItem in rootElem.findall('.//{*}lineItems'):
                    item = {}
                    for child in lineItem:
                        tag_name = child.tag.split('}')[-1]
                        item[tag_name] = child.text.strip() if child.text else ""
                    body.append(item)

                # unique keys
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
                # ----------------------

                Location = getName(row, 'Location')
                CompanyName = ""
                cardcode = ""

                for key, value in EVER_PLUS_STORES.items():
                    if normalize(Location) in normalize(value):
                        CompanyName = value
                        cardcode = key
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
            # ---------------------------------------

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
    try:
        root = await process_data(selected_file)

        po_number = root.attrib.get("documentId", "")
        
        delivery_date = root.findtext(".//{*}deliveryDate/{*}from/{*}date", default="")
        if not delivery_date:
            delivery_date = root.findtext(".//{*}deliveryDate/{*}date", default="")

        xml_root = ET.Element("xml")
        document = ET.SubElement(xml_root, 'document')

        # Header
        header = ET.SubElement(document, 'header')

        notes = root.findtext(".//{*}notes", default="")
        notes = parse_description(notes)

        ET.SubElement(header, 'cardcode').text = '' # notes['dlvLocation']
        ET.SubElement(header, 'cardname').text = notes['dlvLocation']
        ET.SubElement(header, 'poNumber').text = po_number
        ET.SubElement(header, 'dateEntry').text = delivery_date
        ET.SubElement(header, 'dateReceipt').text = delivery_date

        footer = ET.SubElement(document, 'footer')
        importantNotification = ET.SubElement(footer, 'ImportantNotification')

        setSubElement(importantNotification, 'Remarks', 'Puregold V1 - ' + po_number + ', ' + notes['dlvLocation'] + ', ' + notes['dlvAddress'])

        # Body
        body = ET.SubElement(document, 'body')
                
        items = []
        for node in root.iter():
            has_id = node.find("{*}itemId") is not None
            has_qty = node.find("{*}requestedQuantity") is not None
            if has_id or has_qty:
                items.append(node)
        total = 0
        for item in items:
            article = ET.SubElement(body, 'article')

            line_no = item.get("lineItemNumber", "")
            sku = item.findtext("{*}itemId/{*}gtin", "")
            if not sku:
                sku = item.findtext("{*}gtin", "")

            desc = item.findtext("{*}description", "")
            desc = parse_description(desc)
            rq = item.find("{*}requestedQuantity")
            qty = ""

            monetaryAmount = item.findtext("{*}netPrice/{*}monetaryAmount", "0")
            monetaryAmount = str(monetaryAmount).strip()
            amount = Decimal(monetaryAmount)
            total += amount

            if rq is not None:
                qty = rq.get("ordered", "")
                if not qty:
                    qty = rq.text

            setSubElement(article, 'lineNumber', line_no)
            setSubElement(article, 'sku', desc['sku'])
            setSubElement(article, 'description', desc['description'])
            setSubElement(article, 'qty', qty)
            setSubElement(article, 'discount', desc['vendorSpecDs'].replace('-', ''))
            setSubElement(article, 'buyUM', desc['buyUM'])
            setSubElement(article, 'buyCost', desc['buyCost'])

        ET.SubElement(footer, 'poCost').text = str(total)

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)

async def puregold_v4_xml(selected_file):
    try:
        root = await process_data(selected_file)

        xml_root = ET.Element("xml")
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

        ET.SubElement(header, 'cardcode').text = ''
        ET.SubElement(header, 'cardname').text = desc.get('dlvLocation', '')
        ET.SubElement(header, 'poNumber').text = po_number
        ET.SubElement(header, 'dateEntry').text = document_date
        ET.SubElement(header, 'dateDelivery').text = delivery_date
        ET.SubElement(header, 'dateCancel').text = cancelled_date

        footer = ET.SubElement(document, 'footer')
        importantNotification = ET.SubElement(footer, 'ImportantNotification')

        remarks_str = f"Puregold V4 - {po_number}, {desc.get('dlvLocation', '')}, {desc.get('dlvAddress', '')}"
        setSubElement(importantNotification, 'Remarks', remarks_str)

        body = ET.SubElement(document, 'body')

        total_po_cost = Decimal("0.00")

        for item in root.iter():
            if item.tag.endswith("orderLineItem"):
                sku = item.findtext("{*}tradeItemId/{*}additionalTradeItemId/{*}value", "")

                description = item.findtext("{*}description", "")

                rq = item.find("{*}requestedQuantity")
                qty = rq.findtext("{*}value", "0") if rq is not None else "0"
                uom = rq.attrib.get("unitOfMeasure", "") if rq is not None else ""

                price_elem = item.find("{*}amountPerUnit/{*}monetaryAmount")
                price_str = price_elem.text.strip() if price_elem is not None else "0"

                amount_elem = item.find("{*}netPrice/{*}monetaryAmount")
                amount_str = amount_elem.text.strip() if amount_elem is not None else "0"

                discount_raw = item.findtext("{*}additionalOrderLineInstruction", default="")
                discount_data = parse_description(discount_raw)
                discount_val = discount_data.get('vendorSpecsDs', '').replace('-', '')

                total_po_cost += Decimal(amount_str)

                article = ET.SubElement(body, 'article')
                setSubElement(article, 'lineNumber', sku)
                setSubElement(article, 'sku', sku)
                setSubElement(article, 'description', description)
                setSubElement(article, 'qty', qty)
                setSubElement(article, 'discount', discount_val)
                setSubElement(article, 'buyUM', uom)
                setSubElement(article, 'buyCost', price_str)

        ET.SubElement(footer, 'poCost').text = str(total_po_cost)

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)


async def ultramega_xml(selected_file):
    content = await selected_file.read()
    zip_bytes = BytesIO(content)
    xml_root = ET.Element("documents")

    try:
        with ZipFile(zip_bytes) as z:
            for filename in z.namelist():
                if not filename.endswith(".xml"):
                    continue

                try:
                    root = ET.fromstring(z.read(filename))
                except ET.ParseError as e:
                    continue

                try:
                    document = ET.SubElement(xml_root, "document")

                    header = ET.SubElement(document, "header")

                    po_number = root.findtext("orderId", "N/A")
                    delivery_date = root.attrib.get("orderDate", "N/A")

                    ship_to = root.find("orderLogisticalInformation/shipToLogistics/shipTo")
                    cardCode = ship_to.findtext("gln", "") if ship_to is not None else ""
                    cardName = ship_to.findtext("name", "") if ship_to is not None else ""

                    ET.SubElement(header, "poNumber").text = po_number
                    ET.SubElement(header, "cardcode").text = cardCode
                    ET.SubElement(header, "cardname").text = cardName
                    ET.SubElement(header, "dateEntry").text = delivery_date
                    ET.SubElement(header, "dateReceipt").text = delivery_date

                    body = ET.SubElement(document, "body")
                    total = Decimal("0")

                    for item in root.iter():
                        rq = item.find("{*}requestedQuantity")
                        if rq is None:
                            continue

                        article = ET.SubElement(body, "article")

                        lineNumber = item.attrib.get("number", "")
                        sku = item.findtext("{*}tradeItemId/{*}gtin", "")
                        desc = item.findtext("{*}description", "")

                        qty = rq.findtext("{*}value", "")
                        uom = rq.attrib.get("unitOfMeasure", "")

                        price_elem = item.find("{*}netPrice/{*}monetaryAmount")
                        try:
                            price = Decimal(
                                price_elem.text.replace(",", "")
                            ) if price_elem is not None else Decimal("0")
                        except (InvalidOperation, AttributeError):
                            price = Decimal("0")

                        total += price

                        setSubElement(article, "lineNumber", lineNumber)
                        setSubElement(article, "sku", sku)
                        setSubElement(article, "description", desc)
                        setSubElement(article, "qty", qty)
                        setSubElement(article, "buyUM", uom)
                        setSubElement(article, "buyCost", f"{price:.2f}")
                        setSubElement(article, "discount", f"{price:.2f}")
                        setSubElement(article, "discountRemarks", f"{price:.2f}")

                    footer = ET.SubElement(document, "footer")
                    imp = ET.SubElement(footer, "ImportantNotification")
                    setSubElement(imp, "Remarks", f"Ultra Mega - {po_number}")
                    ET.SubElement(footer, "poCost").text = f"{total:.2f}"

                except Exception as e:
                    traceback.print_exc()
                    continue

        return success_response(selected_file, xml_root)
    except Exception as e:
        return failed_conversion_message(e)


async def super8_xml(selected_file):
    content = await selected_file.read()
    csv_file = StringIO(content.decode("utf-8", errors="ignore"), newline="")

    header_csv = {}

    try:
        reader = csv.reader(csv_file)

        for row in reader:
            if row and row[0].strip().replace('"', '') == "Quantity":
                break

            if len(row) < 2:
                continue

            for i in range(0, len(row), 2):
                key = row[i].strip().replace('"', '')
                value = row[i + 1].strip().replace('"', '') if i + 1 < len(row) else ""

                if key == "Destination Address" and value:
                    for code, address in SUPER_8.items():
                        if value.lower().split(" ")[0] in address.lower():
                            header_csv["cardcode"] = code
                            header_csv["cardname"] = "SUPER 8 RETAIL SYSTEMS INC."
                            break

                header_csv[key] = value

        # ========= SAFE HEADER ACCESS =========
        po_no = header_csv.get("PO No.", "")

        cardcode = header_csv.get("cardcode", "")
        cardname = header_csv.get("cardname", "")

        try:
            document_date = datetime.strptime(
                header_csv.get("PO Date", ""), "%Y%m%d"
            ).date()
        except Exception:
            document_date = ""

        try:
            delivery_date = datetime.strptime(
                header_csv.get("Delivery Date", ""), "%Y%m%d"
            ).date()
        except Exception:
            delivery_date = ""

        # ========= XML ROOT =========
        xml_root = ET.Element("xml")
        document = ET.SubElement(xml_root, "document")

        header = ET.SubElement(document, "header")
        ET.SubElement(header, "poNumber").text = po_no
        ET.SubElement(header, "cardcode").text = cardcode
        ET.SubElement(header, "cardname").text = cardname
        ET.SubElement(header, "dateReceipt").text = str(document_date)
        ET.SubElement(header, "dateDelivery").text = str(delivery_date)
        ET.SubElement(header, "address").text = header_csv.get("Destination Address", "")

        # ========= FOOTER =========
        footer = ET.SubElement(document, "footer")
        imp = ET.SubElement(footer, "ImportantNotification")

        def s(val):
            return "" if val is None else str(val)

        ET.SubElement(imp, 'Remarks').text = (
                s(header_csv.get('Sender')) + " - " +
                s(header_csv.get('PO No.')) + ", " +
                s(header_csv.get('Destination Address'))
        )

        # ========= BODY =========
        csv_file.seek(0)
        df = pd.read_csv(csv_file, skiprows=8, on_bad_lines="skip")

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

                unit = str(row.get("Unit", "")).lower()
                sel_um = "PCS" if unit == "cs" else unit.upper()
                idx += 1
                ET.SubElement(article, "lineNumber").text = str(idx)
                ET.SubElement(article, "SKU").text = ""
                ET.SubElement(article, "skuDescription").text = str(row.get("Item Desciption", ""))
                ET.SubElement(article, "buyQuantity").text = str(qty)
                ET.SubElement(article, "buyCost").text = f"{price:.2f}"
                ET.SubElement(article, "selUm").text = sel_um

                poCost += price

        ET.SubElement(footer, "poCost").text = f"{poCost:.2f}"
        return success_response(selected_file, xml_root)

    except Exception as e:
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
                getName(row,'CompanyName'),
                getName(row,'DateEntry'),
                getName(row,'DateReceipt'),
                getName(row,'ImportantRemarks'),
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
        return("Success", f"Converted file saved:\n{output_file}", xml_content)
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

            )

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (poNumber, company, dateEntry, dateReceipt, note1, site_code, site_name), rows in po_groups.items():
            # Document node
            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'company').text = company
            ET.SubElement(header, 'sitecode').text = site_code
            ET.SubElement(header, 'sitename').text = site_name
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

async def sm_v2_xml(selected_file):
    try:
        content = await selected_file.read()       
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))   
        root = tree.getroot()

        for row in root.findall('row'):
            key = (
                getName(row, 'DocumentNumber'),
                getName(row,'SiteCode'),
                getName(row,'SiteName'),
                getName(row,'DateEntry'),
                getName(row,'DateReceipt'),
                getName(row,'TotalAmount'),
                getName(row,'DeliveryMessage')
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")
        
        for (poNumber, cardcode, cardname, dateEntry, dateReceipt, poCost, comment), rows in po_groups.items():
            document = ET.SubElement(xml_root, 'document')
            # Header
            header = ET.SubElement(document, 'header')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'cardcode').text = cardcode
            ET.SubElement(header, 'cardname').text = cardname
            ET.SubElement(header, 'dateReceipt').text = dateEntry
            ET.SubElement(header, 'dateDelivery').text = dateReceipt
                
            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification, 'Remarks').text = 'SM - ' + poNumber + ' ' + str(comment)
            ET.SubElement(footer, 'poCost').text = str(poCost)

            # Body
            body = ET.SubElement(document, 'body')
            
            for row in rows:
                article = ET.SubElement(body, 'article')
                ET.SubElement(article, 'SKU').text = getName(row, 'SKUMatCode')
                ET.SubElement(article, 'skuDescription').text = getName(row, 'Description')
                ET.SubElement(article, 'qty').text = getName(row, 'BuyQty')
                ET.SubElement(article, 'price').text = getName(row, 'BuyCost')
                ET.SubElement(article, 'uom').text = 'PCS'
                ET.SubElement(article, 'discount1').text = getName(row, 'Discount1')
                ET.SubElement(article, 'discount2').text = getName(row, 'Discount2')

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return("Success", f"File Converted:\n{output_file}", xml_content)

    except Exception as e:
        return failed_conversion_message(e)

async def waltermart_xml(selected_file):
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)

        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        po_groups = {}  # RESET

        # Group rows by poNumber
        for xml_row in root.findall('row'):
            key = getName(xml_row, 'poNumber')

            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(xml_row)

        xml_root = ET.Element("xml")

        # Build XML
        for poNumber, rows in po_groups.items():

            document = ET.SubElement(xml_root, 'document')

            # Header
            header = ET.SubElement(document, 'header')

            # By Location
            # cardcode = ''
            # cardname = ''
            # for key, value in WALTERMART_STORES.items():
            #     if (getName(rows[0], 'location')
            #             .replace('WM', '')
            #             .replace('PROD', '')
            #             .replace('WALTERMART-', '')
            #             .replace('PLACE', '')
            #             .replace('BELAIR', 'BEL AIR')
            #             .replace('GEN.TRIAS', 'GEN. TRIAS')
            #             .replace('STA.', 'STA. ')
            #             .replace('QC EROD', 'QUEZON CITY')
            #             .replace('LOS BANOS', 'LOS BA')
            #             .replace('DASMARINAS', 'DASMA')
            #             .replace('BALIWAG', 'BALIUAG') in value):
            #         cardcode = key
            #         cardname = value
            #         break


            ET.SubElement(header, 'location').text = getName(rows[0], 'location')
            ET.SubElement(header, 'poNumber').text = poNumber
            ET.SubElement(header, 'cardcode').text = 'C19-00234'
            ET.SubElement(header, 'cardname').text = 'WALTERMART SUPERMARKET INC.'
            ET.SubElement(header, 'dateEntry').text = getName(rows[0], 'dateEntry')
            ET.SubElement(header, 'dateReceipt').text = getName(rows[0], 'dateReceipt')
            ET.SubElement(header, 'dateCancel').text = getName(rows[0], 'dateCancel')
            ET.SubElement(header, 'poCost').text = getName(rows[0], 'poCost')

            # Footer
            footer = ET.SubElement(document, 'footer')
            importantNotification = ET.SubElement(footer, 'ImportantNotification')
            ET.SubElement(importantNotification, 'Remarks').text = 'Waltermart - PO # ' + poNumber

            # Body
            body = ET.SubElement(document, 'body')


            for xml_row in rows:
                article = ET.SubElement(body, 'article')
                sku = getName(xml_row, 'SKU')
                for key, value in WALTERMART_ITEMS.items():
                    if sku in key:
                        ET.SubElement(article, 'lineNumber').text = getName(xml_row, 'lineNumber')
                        ET.SubElement(article, 'SKU').text = value.get('platform_item_code', '')
                        ET.SubElement(article, 'skuDescription').text = value.get('platform_item_name', '')
                        ET.SubElement(article, 'buyQuantity').text = getName(xml_row, 'buyQuantity')
                        ET.SubElement(article, 'buyCost').text = value.get('unit_price', '')
                        ET.SubElement(article, 'discountRemarks').text = value.get('regular_discount_remarks', '')
                        ET.SubElement(article, 'selUm').text = getName(xml_row, 'selUm')
                        break

        xml_bytes = BytesIO()
        output_file = f"{selected_file.filename}_converted.xml"
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)

        return (
            "Success",
            f"Converted file saved:\n{output_file}",
            xml_bytes.getvalue()
        )

    except Exception as e:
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
                getName(row,'location'),
                getName(row,'company'),
                getName(row,'dateEntry'),
                getName(row,'dateReceipt'),
                getName(row,'poCost'),
                getName(row,'title'),
                getName(row,'note1'),
                getName(row,'vendorName')
            )
            if key not in po_groups:
                po_groups[key] = []
            po_groups[key].append(row)

        xml_root = ET.Element("xml")

        for (poNumber, location, company, dateEntry, dateReceipt, poCost, title, note1, vendorName), rows in po_groups.items():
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
        #ET.ElementTree(xml_root).write(output_file, encoding="utf-8", xml_declaration=True)
        ET.ElementTree(xml_root).write(xml_bytes, encoding="utf-8", xml_declaration=True)
        xml_content = xml_bytes.getvalue()
        return("Success", f"Converted file saved:\n{output_file}", xml_content)
    except Exception as e:
        return failed_conversion_message(e)
