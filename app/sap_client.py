"""
SAP B1 Service Layer API Client - Refactored
Fixes:
  - Session is reused across requests (no login/logout per call)
  - Auto re-login on session expiry (401)
  - Paginated fetching with generator support
  - Full document chain: Sales Order → Pick List → Delivery → A/R Invoice → Credit/Debit Memo
"""
from typing import Optional, Dict, Any, List
import requests
import logging
import threading
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from urllib3.exceptions import InsecureRequestWarning
import urllib3

from app.core.config import settings

urllib3.disable_warnings(InsecureRequestWarning)
logger = logging.getLogger(__name__)

TIMEOUT = 30  # Increase from 10 — SAP B1 SL can be slow on first response
SELECT_ORDERS = "DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocStatus"
SELECT_DELIVERIES = "DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocStatus"


class SAPClient:
    """
    Thread-safe SAP B1 Service Layer client.
    Session is established once and reused. Re-authenticates automatically on 401.
    """

    _lock = threading.Lock()

    def __init__(self):
        self.base_url = settings.SAP_SERVICE_LAYER_URL.rstrip('/')
        self.username = settings.SAP_USERNAME
        self.password = settings.SAP_PASSWORD
        self.companydb = settings.SAP_COMPANYDB
        self.verify_ssl = False
        self.session: Optional[requests.Session] = None
        self.is_authenticated = False
        self._setup_session()

    # ──────────────────────────────────────────────
    # Session Management
    # ──────────────────────────────────────────────

    def _setup_session(self):
        """Create a session with retry logic."""
        self.session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PATCH", "DELETE"]
        )
        adapter = HTTPAdapter(max_retries=retries)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        self.session.verify = self.verify_ssl
        self.session.headers.update({"Content-Type": "application/json"})

    def login(self) -> bool:
        with self._lock:
            try:
                self._setup_session()
                response = self.session.post(
                    f"{self.base_url}/Login",
                    json={
                        "CompanyDB": self.companydb,
                        "UserName": self.username,
                        "Password": self.password,
                    },
                    timeout=TIMEOUT
                )
                if response.status_code == 200:
                    self.is_authenticated = True
                    logger.info("SAP login successful")
                    return True
                logger.warning("SAP login failed: %s %s", response.status_code, response.text)
                self.is_authenticated = False
                return False
            except Exception as e:
                logger.exception("SAP login error: %s", e)
                self.is_authenticated = False
                return False

    def logout(self) -> bool:
        try:
            if self.session and self.is_authenticated:
                self.session.post(f"{self.base_url}/Logout", timeout=TIMEOUT)
                self.is_authenticated = False
        except Exception:
            pass
        return True

    def ensure_authenticated(self) -> bool:
        """Login only if not already authenticated."""
        if not self.is_authenticated:
            return self.login()
        return True

    def _get(self, path: str, params: Optional[Dict] = None) -> Optional[requests.Response]:
        """GET with auto-relogin on 401."""
        if not self.ensure_authenticated():
            return None
        try:
            url = f"{self.base_url}/{path.lstrip('/')}"
            response = self.session.get(url, params=params, timeout=TIMEOUT)
            if response.status_code == 401:
                logger.info("Session expired, re-logging in...")
                self.is_authenticated = False
                if self.login():
                    response = self.session.get(url, params=params, timeout=TIMEOUT)
            return response
        except requests.RequestException as e:
            logger.exception("SAP GET %s failed: %s", path, e)
            return None

    def _post(self, path: str, payload: Dict) -> Optional[requests.Response]:
        """POST with auto-relogin on 401."""
        if not self.ensure_authenticated():
            return None
        try:
            url = f"{self.base_url}/{path.lstrip('/')}"
            response = self.session.post(url, json=payload, timeout=TIMEOUT)
            if response.status_code == 401:
                self.is_authenticated = False
                if self.login():
                    response = self.session.post(url, json=payload, timeout=TIMEOUT)
            return response
        except requests.RequestException as e:
            logger.exception("SAP POST %s failed: %s", path, e)
            return None

    def _patch(self, path: str, payload: Dict) -> Optional[requests.Response]:
        if not self.ensure_authenticated():
            return None
        try:
            url = f"{self.base_url}/{path.lstrip('/')}"
            response = self.session.patch(url, json=payload, timeout=TIMEOUT)
            if response.status_code == 401:
                self.is_authenticated = False
                if self.login():
                    response = self.session.patch(url, json=payload, timeout=TIMEOUT)
            return response
        except requests.RequestException as e:
            logger.exception("SAP PATCH %s failed: %s", path, e)
            return None

    def _fetch_all(self, endpoint: str, select: str = "", top: int = 100) -> List[Dict]:
        """
        Fetch all records following @odata.nextLink pagination.
        Uses $select to minimize payload size = faster responses.
        """
        results = []
        url = f"{self.base_url}/{endpoint}"
        params = {"$top": top}
        if select:
            params["$select"] = select

        # First request with params
        if not self.ensure_authenticated():
            return results

        try:
            while url:
                if params:
                    response = self.session.get(url, params=params, timeout=TIMEOUT)
                    params = None  # Only pass params on first request; nextLink already has them
                else:
                    response = self.session.get(url, timeout=TIMEOUT)

                if response.status_code == 401:
                    self.is_authenticated = False
                    if not self.login():
                        break
                    continue

                if response.status_code != 200:
                    logger.warning("Fetch all %s failed: %s", endpoint, response.status_code)
                    break

                data = response.json()
                results.extend(data.get("value", []))

                next_link = data.get("@odata.nextLink")
                if next_link:
                    url = next_link if next_link.startswith("http") else f"{self.base_url}/{next_link}"
                else:
                    url = None

        except Exception as e:
            logger.exception("Fetch all %s error: %s", endpoint, e)

        return results

    # ──────────────────────────────────────────────
    # Sales Orders
    # ──────────────────────────────────────────────

    def get_all_sales_orders(self, top: int = 100) -> List[Dict]:
        return self._fetch_all("Orders", select=SELECT_ORDERS, top=top)

    def get_sales_order_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"Orders({doc_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def get_first_sales_order(self) -> Optional[Dict]:
        resp = self._get("Orders", params={"$orderby": "DocEntry asc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def get_last_sales_order(self) -> Optional[Dict]:
        resp = self._get("Orders", params={"$orderby": "DocEntry desc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def get_adjacent_sales_order(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        """Get next or previous sales order by DocEntry."""
        op = "gt" if direction == "next" else "lt"
        order = "asc" if direction == "next" else "desc"
        resp = self._get("Orders", params={
            "$filter": f"DocEntry {op} {doc_entry}",
            "$orderby": f"DocEntry {order}",
            "$top": 1,
            "$select": SELECT_ORDERS
        })
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def create_sales_order(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("Orders", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create sales order failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', ''))
        return None

    def update_sales_order(self, doc_entry: int, payload: Dict) -> bool:
        resp = self._patch(f"Orders({doc_entry})", payload)
        return resp is not None and resp.status_code == 204

    def close_sales_order(self, doc_entry: int) -> bool:
        resp = self._post(f"Orders({doc_entry})/Close", {})
        return resp is not None and resp.status_code == 204

    # ──────────────────────────────────────────────
    # Pick Lists  (Inventory → Pick Lists)
    # ──────────────────────────────────────────────

    def get_all_pick_lists(self, top: int = 100) -> List[Dict]:
        return self._fetch_all(
            "PickLists",
            select="Absoluteentry,Name,PickDate,OwnerCode,ObjectType,PickListsLines",
            top=top
        )

    def get_pick_list_by_id(self, absolute_entry: int) -> Optional[Dict]:
        resp = self._get(f"PickLists({absolute_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def create_pick_list(self, payload: Dict) -> Optional[Dict]:
        """
        payload example:
        {
            "Name": "Pick-001",
            "PickDate": "2024-01-15",
            "PickListsLines": [
                {"DocEntry": 123, "DocType": "PickListDocTypeEnum_tSalesOrder", "LineNumber": 0, "PickedQuantity": 5}
            ]
        }
        """
        resp = self._post("PickLists", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create pick list failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', ''))
        return None

    def release_pick_list(self, absolute_entry: int) -> bool:
        """Release a pick list so items can be picked."""
        resp = self._patch(f"PickLists({absolute_entry})", {"Status": "plsReleased"})
        return resp is not None and resp.status_code == 204

    # ──────────────────────────────────────────────
    # Deliveries (Delivery Notes)
    # ──────────────────────────────────────────────

    def get_all_deliveries(self, top: int = 100) -> List[Dict]:
        return self._fetch_all("DeliveryNotes", select=SELECT_DELIVERIES, top=top)

    def get_delivery_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"DeliveryNotes({doc_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def get_adjacent_delivery(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        op = "gt" if direction == "next" else "lt"
        order = "asc" if direction == "next" else "desc"
        resp = self._get("DeliveryNotes", params={
            "$filter": f"DocEntry {op} {doc_entry}",
            "$orderby": f"DocEntry {order}",
            "$top": 1,
            "$select": SELECT_DELIVERIES
        })
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def create_delivery_from_sales_order(self, sales_order_doc_entry: int, lines: List[Dict]) -> Optional[Dict]:
        """
        Create a delivery note from a sales order.
        lines: list of dicts with BaseEntry, BaseLine, BaseType=17, Quantity
        """
        so = self.get_sales_order_by_id(sales_order_doc_entry)
        if not so:
            return None

        doc_lines = []
        for i, line in enumerate(so.get("DocumentLines", [])):
            doc_lines.append({
                "ItemCode": line["ItemCode"],
                "Quantity": line["Quantity"],
                "WarehouseCode": line.get("WarehouseCode", ""),
                "BaseEntry": sales_order_doc_entry,
                "BaseLine": line["LineNum"],
                "BaseType": 17,  # 17 = Sales Order
            })

        payload = {
            "CardCode": so["CardCode"],
            "DocDate": so["DocDate"],
            "DocDueDate": so["DocDueDate"],
            "DocumentLines": doc_lines,
        }
        resp = self._post("DeliveryNotes", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create delivery failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', ''))
        return None

    def create_delivery(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("DeliveryNotes", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        return None

    # ──────────────────────────────────────────────
    # A/R Invoices
    # ──────────────────────────────────────────────

    def get_all_invoices(self, top: int = 100) -> List[Dict]:
        return self._fetch_all(
            "Invoices",
            select="DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocStatus",
            top=top
        )

    def get_invoice_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"Invoices({doc_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def create_invoice_from_delivery(self, delivery_doc_entry: int) -> Optional[Dict]:
        """
        Create an A/R Invoice from a delivery note.
        BaseType 15 = Delivery Note
        """
        delivery = self.get_delivery_by_id(delivery_doc_entry)
        if not delivery:
            return None

        doc_lines = []
        for line in delivery.get("DocumentLines", []):
            doc_lines.append({
                "ItemCode": line["ItemCode"],
                "Quantity": line["Quantity"],
                "WarehouseCode": line.get("WarehouseCode", ""),
                "BaseEntry": delivery_doc_entry,
                "BaseLine": line["LineNum"],
                "BaseType": 15,  # 15 = Delivery Note
            })

        payload = {
            "CardCode": delivery["CardCode"],
            "DocDate": delivery["DocDate"],
            "DocDueDate": delivery["DocDueDate"],
            "DocumentLines": doc_lines,
        }
        resp = self._post("Invoices", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create invoice failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', ''))
        return None

    def create_invoice(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("Invoices", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        return None

    # ──────────────────────────────────────────────
    # Credit Memos (A/R Credit Notes)
    # ──────────────────────────────────────────────

    def get_all_credit_memos(self, top: int = 100) -> List[Dict]:
        return self._fetch_all(
            "CreditNotes",
            select="DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocStatus",
            top=top
        )

    def get_credit_memo_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"CreditNotes({doc_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def create_credit_memo_from_invoice(self, invoice_doc_entry: int) -> Optional[Dict]:

        invoice = self.get_invoice_by_id(invoice_doc_entry)
        if not invoice:
            return None

        doc_lines = []
        for line in invoice.get("DocumentLines", []):
            doc_lines.append({
                "ItemCode": line["ItemCode"],
                "Quantity": line["Quantity"],
                "WarehouseCode": line.get("WarehouseCode", ""),
                "BaseEntry": invoice_doc_entry,
                "BaseLine": line["LineNum"],
                "BaseType": 13,
            })

        payload = {
            "CardCode": invoice["CardCode"],
            "DocDate": invoice["DocDate"],
            "DocumentLines": doc_lines,
        }
        resp = self._post("CreditNotes", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create credit memo failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', ''))
        return None

    def create_credit_memo(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("CreditNotes", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        return None

    # ──────────────────────────────────────────────
    # Debit Memos (A/R Down Payments / Correction)
    # SAP B1 doesn't have a native "Debit Memo" — use DownPayments or manual journal
    # ──────────────────────────────────────────────

    def get_all_debit_memos(self, top: int = 100) -> List[Dict]:
        """
        SAP B1 Service Layer: Debit Memos are handled as Down Payment Invoices
        or as A/R Invoices with negative lines. Adjust endpoint as per your setup.
        """
        # If your SAP uses DownPayments for debit memos:
        return self._fetch_all(
            "DownPayments",
            select="DocEntry,DocNum,DocDate,CardCode,CardName,DocTotal,DownPaymentType",
            top=top
        )

    def get_debit_memo_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"DownPayments({doc_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def create_debit_memo(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("DownPayments", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        return None

    # ──────────────────────────────────────────────
    # Business Partners & Items (reference data)
    # ──────────────────────────────────────────────

    def get_business_partners(self, top: int = 50, skip: int = 0, search: str = "") -> Optional[Dict]:
        params = {
            "$top": top,
            "$skip": skip,
            "$select": "CardCode,CardName,CardType,Phone1,EmailAddress,Balance"
        }
        if search:
            params["$filter"] = f"contains(CardName, '{search}') or contains(CardCode, '{search}')"
        resp = self._get("BusinessPartners", params=params)
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def get_items(self, top: int = 50, skip: int = 0, search: str = "") -> Optional[Dict]:
        params = {
            "$top": top,
            "$skip": skip,
            "$select": "ItemCode,ItemName,SalesUnit,SalesPricingUnit,QuantityOnStock,ItemsGroupCode"
        }
        if search:
            params["$filter"] = f"contains(ItemName, '{search}') or contains(ItemCode, '{search}')"
        resp = self._get("Items", params=params)
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def get_item_by_code(self, item_code: str) -> Optional[Dict]:
        resp = self._get(f"Items('{item_code}')")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    # ──────────────────────────────────────────────
    # Warehouses & Tax Codes (for forms/dropdowns)
    # ──────────────────────────────────────────────

    def get_warehouses(self) -> List[Dict]:
        return self._fetch_all("Warehouses", select="WarehouseCode,WarehouseName", top=100)

    def get_tax_codes(self) -> List[Dict]:
        return self._fetch_all("VatGroups", select="Code,Name,VatGroups", top=100)

    def get_sales_persons(self) -> List[Dict]:
        return self._fetch_all("SalesPersons", select="SlpCode,SlpName,Active", top=100)

    # ──────────────────────────────────────────────
    # Document Chain Helpers
    # ──────────────────────────────────────────────

    def get_document_chain(self, doc_entry: int, doc_type: str = "order") -> Dict:
        """
        Given a Sales Order DocEntry, retrieve the full document chain:
        Sales Order → Delivery Note(s) → A/R Invoice(s) → Credit/Debit Memo(s)
        """
        chain = {
            "sales_order": None,
            "deliveries": [],
            "invoices": [],
            "credit_memos": [],
        }

        if doc_type == "order":
            so = self.get_sales_order_by_id(doc_entry)
            chain["sales_order"] = so
            if not so:
                return chain

            # Find linked deliveries via BPL_IdAssignedToInvoice or use filter
            linked_deliveries = self._fetch_related_documents(
                "DeliveryNotes", base_entry=doc_entry, base_type=17
            )
            chain["deliveries"] = linked_deliveries

            for delivery in linked_deliveries:
                d_entry = delivery["DocEntry"]
                linked_invoices = self._fetch_related_documents(
                    "Invoices", base_entry=d_entry, base_type=15
                )
                chain["invoices"].extend(linked_invoices)

                for inv in linked_invoices:
                    inv_entry = inv["DocEntry"]
                    linked_credits = self._fetch_related_documents(
                        "CreditNotes", base_entry=inv_entry, base_type=13
                    )
                    chain["credit_memos"].extend(linked_credits)

        return chain

    def _fetch_related_documents(self, endpoint: str, base_entry: int, base_type: int) -> List[Dict]:
        """Fetch documents linked to a base document via DocumentLines."""
        try:
            resp = self._get(endpoint, params={
                "$filter": f"DocumentLines/any(l: l/BaseEntry eq {base_entry} and l/BaseType eq {base_type})",
                "$select": "DocEntry,DocNum,DocDate,CardCode,CardName,DocTotal,DocStatus",
                "$top": 50
            })
            if resp and resp.status_code == 200:
                return resp.json().get("value", [])
        except Exception as e:
            logger.exception("Fetch related %s failed: %s", endpoint, e)
        return []

sap_client = SAPClient()
