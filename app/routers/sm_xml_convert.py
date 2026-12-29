"""
Pilot migration for the mapping-profile roadmap, Phase 2.

Replaces sm_v1_sap_xml AND sm_v2_xml with a single converter. Which schema
(v1's DocumentType/SKUMatCode/BuyQty vs v2's DocumentTitle/ArticleCode/Qty)
is resolved via the active MappingProfile for platform='SM', format='xml' —
switch the active profile in the DB/UI, not in this file, when SM changes
their export again.
"""
import traceback
import pprint
from io import BytesIO
import xml.etree.ElementTree as ET

from app.database import SessionLocal
from app.routers.mapping_engine import FieldResolver, load_active_profile, MissingRequiredFieldError
from converter.customers_map import SM_STORES
from converter.original_price import SM_PRICE
from converter.converter import success_response, failed_conversion_message  # reuse existing helpers


SELF_MAPPING = {
    "SMCo THE PARKWAY GENERAL TRIAS CAVI": "SMCO PARKWAY GENERAL TRIAS",
    "SVI SM EAST ORTIGAS": "SVI ORTIGAS",
    "SMCo DASSALITRAN": "SMCO DAS-SALITRAN",
    "SMCo CEDAR PEAK BAGUIO": "SMCo CEDAR PEAK",
    "SMCo CHERRY SUMULONG": "SMCo ANTIPOLO",
    "SVI ANTIPOLO": "SVI COGEO ANTIPOLO",
    "SMCo AGORA LUCENA": "SMCO CM RECTO LUCENA",
    "SMCo METRO PLAZA VICAS CAMARIN": "SMCo CAMARIN",
}


async def sm_xml_convert(selected_file):
    """
    Unified SM XML converter. Field names are resolved through the active
    MappingProfile — this function itself never changes when SM's export
    schema changes, only the profile data does.
    """
    db = SessionLocal()
    try:
        content = await selected_file.read()
        selected_file.file.seek(0)
        tree = ET.parse(BytesIO(content))
        root = tree.getroot()

        profile = load_active_profile(db, platform="SM", format="xml")
        resolver = FieldResolver(profile)

        header_fields = resolver.fields_by_role("header_key")
        po_groups = {}

        # -------- group rows into documents by header fields --------
        row_elements = root.findall("row")
        for row in row_elements:
            try:
                key = tuple(resolver.get(row, f) for f in header_fields)
            except MissingRequiredFieldError as e:
                # A required header field is missing on this row — this is
                # exactly the class of bug that silently zeroed out
                # sm_v1_sap_xml before. Now it surfaces immediately instead
                # of producing an empty/wrong document downstream.
                print(f"[sm_xml_convert] Skipping row due to mapping error: {e}")
                continue

            po_groups.setdefault(key, []).append(row)

        xml_root = ET.Element("xml")
        no_sites = set()

        def get_sort_key(item):
            h, _ = item
            key_dict = dict(zip(header_fields, h))
            effective_name = SELF_MAPPING.get(key_dict.get("site_name", ""), key_dict.get("site_name", ""))
            store_info = SM_STORES.get(effective_name, {})

            date_str = key_dict.get("date_receipt", "")
            try:
                parts = date_str.split("/")
                sortable_date = f"{parts[2]}/{parts[0]}/{parts[1]}"
            except Exception:
                sortable_date = date_str

            return (
                store_info.get("Warehouse", ""),
                sortable_date,
                effective_name.upper(),
            )

        for key, rows in sorted(po_groups.items(), key=get_sort_key):
            key_dict = dict(zip(header_fields, key))

            document_number = key_dict.get("document_number", "")
            site_name = key_dict.get("site_name", "")
            date_cancel = key_dict.get("date_cancel", "")

            total = 0
            document = ET.SubElement(xml_root, "document")

            header = ET.SubElement(document, "header")
            ET.SubElement(header, "DocumentType").text = key_dict.get("document_type", "")

            card_code = ""
            card_name = ""
            warehouse = ""
            item_warehouse = ""

            store = SM_STORES.get(site_name, {})
            self_store = SELF_MAPPING.get(site_name, "")

            if self_store:
                site_name = self_store

            if self_store in SM_STORES:
                curr_store = SM_STORES.get(self_store, {})
                card_code = curr_store.get("CardCode", "")
                card_name = curr_store.get("CardName", "")
                warehouse = curr_store.get("Warehouse", "")
                item_warehouse = curr_store.get("ItemWarehouse", "")
            elif store or site_name in SM_STORES:
                card_code = store.get("CardCode", "Unknown")
                card_name = store.get("CardName", "Unknown")
                warehouse = store.get("Warehouse", "")
                item_warehouse = store.get("ItemWarehouse", "")
            else:
                no_sites.add(f"{document_number} - {site_name}")

            ET.SubElement(header, "SiteCode").text = card_code
            ET.SubElement(header, "CompanyName").text = card_name
            ET.SubElement(header, "PostDate").text = key_dict.get("post_date", "")
            ET.SubElement(header, "PostTime").text = key_dict.get("post_time", "")
            ET.SubElement(header, "VendorName").text = key_dict.get("vendor_name", "")
            ET.SubElement(header, "VendorCode").text = key_dict.get("vendor_code", "")
            ET.SubElement(header, "TermsDiscount").text = key_dict.get("terms_discount", "")
            ET.SubElement(header, "SiteName").text = site_name
            ET.SubElement(header, "SiteAddress").text = key_dict.get("site_address", "")
            ET.SubElement(header, "SiteTIN").text = key_dict.get("site_tin", "")
            ET.SubElement(header, "DocumentNumber").text = document_number
            ET.SubElement(header, "DateEntry").text = key_dict.get("date_entry", "")
            ET.SubElement(header, "DateCancel").text = date_cancel
            ET.SubElement(header, "DateReceipt").text = key_dict.get("date_receipt", "")
            ET.SubElement(header, "DiscountMessage").text = ""
            ET.SubElement(header, "ArticleCount").text = ""
            ET.SubElement(header, "DeliveryMessage").text = key_dict.get("delivery_message", "")
            ET.SubElement(header, "Remarks").text = f"PO# {document_number} - SM V1 \n CANCEL DATE: {date_cancel}"
            ET.SubElement(header, "Warehouse").text = warehouse
            ET.SubElement(header, "ShipToCode").text = site_name.upper()

            body = ET.SubElement(document, "body")
            LineNumber = 0
            aggregated_items = {}

            for row in rows:
                try:
                    sku_key = resolver.get(row, "article_code")
                except MissingRequiredFieldError as e:
                    print(f"[sm_xml_convert] {e}")
                    continue

                product_data = SM_PRICE.get(sku_key)
                if not product_data:
                    print(f"Warning: SKU {sku_key} not found in SM Items")
                    continue

                qty = resolver.get_float(row, "qty", default=0.0)

                if sku_key in aggregated_items:
                    # Same SKU repeating across rows (e.g. multiple Prepack_Site
                    # destinations under one Cross Dock Collective PO) — summed
                    # into one line. If per-site breakdown is ever needed instead,
                    # key aggregated_items by (sku_key, some site field) here.
                    aggregated_items[sku_key]["total_qty"] += qty
                else:
                    aggregated_items[sku_key] = {
                        "total_qty": qty,
                        "platform_item_code": product_data["platform_item_code"],
                        "platform_item_name": product_data["platform_item_name"],
                        "unit_price": float(str(product_data["unit_price"]).replace(",", "")),
                        "display_price": product_data["unit_price"],
                        "discount": product_data["regular_discount"],
                        "discount_remarks": product_data["regular_discount_remarks"],
                        "BuyUM": resolver.get(row, "unit_of_measure"),
                        "UPC": resolver.get(row, "upc"),
                        "Package": resolver.get(row, "package"),
                        "SellUM": resolver.get(row, "sell_unit_of_measure"),
                    }

            for sku_key, item in aggregated_items.items():
                LineNumber += 1
                article = ET.SubElement(body, "article")

                item_total_price = item["unit_price"] * item["total_qty"]
                total += item_total_price

                ET.SubElement(article, "LineNumber").text = str(LineNumber)
                ET.SubElement(article, "SKUMatCode").text = str(item["platform_item_code"])
                ET.SubElement(article, "Description").text = str(item["platform_item_name"])
                ET.SubElement(article, "BuyQty").text = str(item["total_qty"])
                ET.SubElement(article, "BuyCost").text = str(item["display_price"])
                ET.SubElement(article, "Discount").text = str(item["discount"])
                ET.SubElement(article, "DiscountRemarks").text = str(item["discount_remarks"])
                ET.SubElement(article, "BuyUM").text = str(item["BuyUM"])
                ET.SubElement(article, "UPC").text = str(item["UPC"])
                ET.SubElement(article, "Package").text = str(item["Package"])
                ET.SubElement(article, "SellUM").text = str(item["SellUM"])
                ET.SubElement(article, "Warehouse").text = item_warehouse

            footer = ET.SubElement(document, "footer")
            ET.SubElement(footer, "TotalAmount").text = "{:.2f}".format(total)

        if no_sites:
            pprint.pprint(f"Unmapped sites: {no_sites}")

        return success_response(selected_file, xml_root)

    except Exception as e:
        traceback.print_exc()
        return failed_conversion_message(e)
    finally:
        db.close()
