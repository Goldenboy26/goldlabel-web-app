"""
SAP B1 Service Layer API Client
"""
from typing import Optional, Dict, Any
import threading
import requests
import logging
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.security import verify_token

logger = logging.getLogger(__name__)
TIMEOUT = 120

# if not settings.DEBUG and not settings.SAP_VERIFY_SSL:
    # logger.warning("SAP_VERIFY_SSL is False: SSL verification is disabled - this is insecure in production")

SELECT_ORDERS = "DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocStatus"
SELECT_DELIVERIES = "DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocStatus"


class SAPClient:
    _lock = threading.Lock()

    def __init__(self):
        self.base_url = settings.SAP_SERVICE_LAYER_URL.rstrip('/')
        self.username = settings.SAP_USERNAME
        self.password = settings.SAP_PASSWORD
        self.companydb = settings.SAP_COMPANYDB
        self.verify_ssl = False
        self.session: Optional[requests.Session] = requests.Session()
        self.session_id: str = ""
        self.is_authenticated = False
        self.next_link = ""
        self._setup_session()

    def _setup_session(self):
        if self.session is None:
            self.session = requests.Session()
            retries = Retry(
                total=3,
                backoff_factor=0.5,
                status_forcelist=[500, 502, 503, 504],
                allowed_methods=["GET", "POST", "PATCH"]
            )
            adapter = HTTPAdapter(max_retries=retries)
            self.session.mount("https://", adapter)
            self.session.mount("http://", adapter)
            self.session.verify = False
            self.session.headers.update({"Content-Type": "application/json"})

    def ensure_session(self) -> bool:
        if self.session is None:
            self._setup_session()

        if not self.is_authenticated:
            return self.login()

        return True

    def login(self) -> bool:
        with self._lock:
            try:
                self._setup_session()
                retries = Retry(total=3, backoff_factor=0.3, status_forcelist=[500, 502, 503, 504], allowed_methods=["POST", "GET"])
                adapter = HTTPAdapter(max_retries=retries)
                self.session.mount("https://", adapter)
                self.session.mount("http://", adapter)

                login_url = f"{self.base_url}/Login"
                login_payload = {
                    "CompanyDB": self.companydb,
                    "UserName": self.username,
                    "Password": self.password,
                }
                response = self.session.post(
                    login_url,
                    json=login_payload,
                    verify=False,
                    timeout=TIMEOUT
                )
                if response.status_code == 200:
                    data = response.json()
                    self.session_id = data["SessionId"]
                    self.session.headers.update({
                        "Cookie": f"B1SESSION={self.session_id}"
                    })
                    self.is_authenticated = True
                    return True
                # elif response.status_code == 401:
                #     logger.warning("Session expired. Re-authenticating...")
                #     self.is_authenticated = True
                #     self._setup_session()
                #     return True
                else:
                    self.is_authenticated = False
                    logger.debug("SAP login failed: status=%s, body=%s", response.status_code, response.text)
                    return False
            except requests.RequestException as e:
                # print('REQUEST')
                self.is_authenticated = False
                logger.exception("SAP login request failed: %s", e)
                return False
            except Exception as e:
                # print('UNEXPECT')
                self.is_authenticated = False
                logger.exception("Unexpected error during SAP login: %s", e)
                return False

        self.is_authenticated = False
        return False

    def logout(self) -> bool:
        try:
            if self.session and self.is_authenticated:
                logout_url = f"{self.base_url}/Logout"
                try:
                    self.session.post(logout_url, verify=False, timeout=TIMEOUT)
                except requests.RequestException:
                    logger.exception("Failed to cleanly logout from SAP Service Layer")
                self.is_authenticated = False
                self.session = None
            return True
        except Exception as e:
            logger.exception("Unexpected error during SAP logout: %s", e)
            return False

    def execute_sql_view(self, view_name: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Execute a SQL View and return results."""
        if not self.is_authenticated:
            if not self.login():
                return None

        try:
            exec_url = f"{self.base_url}/SQLViews('{view_name}')/Expose"
            response = self.session.post(exec_url, verify=self.verify_ssl, timeout=TIMEOUT)

            if response.status_code == 204:
                # Get data from the exposed view
                data_url = f"{self.base_url}/view.svc/{view_name}"
                data_response = self.session.get(data_url, verify=self.verify_ssl, timeout=TIMEOUT)

                if data_response.status_code == 200:
                    return data_response.json()

            logger.debug("SQL view expose/get failed for %s: %s", view_name, getattr(response, 'status_code', 'no-response'))
            return None
        except requests.RequestException as e:
            logger.exception("SAP SQL view request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error in execute_sql_view: %s", e)
            return None

    def get_orders(self, top: int = 10, skip: int = 0) -> Optional[Dict]:
        # if not self.is_authenticated:
        #     if not self.login():
        #         return None

        try:
            self.login()
            orders_url = f"{self.base_url}/Orders?$top={top}&$skip={skip}"
            response = self.session.get(orders_url, verify=False, timeout=TIMEOUT)

            if response.status_code == 200:
                return response.json()
            logger.debug("Get orders failed: status=%s", response.status_code)
            return None
        except requests.RequestException as e:
            logger.exception("Get orders request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting orders: %s", e)
            return None

    # def get_business_partners(self, top: int = 10, skip: int = 0) -> Optional[Dict]:
    #     if not self.is_authenticated:
    #         if not self.login():
    #             return None
    #
    #     try:
    #         bp_url = f"{self.base_url}/BusinessPartners?$top={top}&$skip={skip}"
    #         response = self.session.get(bp_url, verify=False, timeout=TIMEOUT)
    #
    #         if response.status_code == 200:
    #             return response.json()
    #         logger.debug("Get business partners failed: status=%s", response.status_code)
    #         return None
    #     except requests.RequestException as e:
    #         logger.exception("Get business partners request failed: %s", e)
    #         return None
    #     except Exception as e:
    #         logger.exception("Unexpected error getting business partners: %s", e)
    #         return None

    def get_items(self, top: int = 10, skip: int = 0) -> Optional[Dict]:
        # if not self.is_authenticated:
        #     if not self.login():
        #         return None

        try:
            self.login()
            items_url = f"{self.base_url}/Items"
            response = self.session.get(items_url, verify=False, timeout=TIMEOUT)

            if response.status_code == 200:
                return response.json()
            logger.debug("Get items failed: status=%s", response.status_code)
            return None
        except requests.RequestException as e:
            logger.exception("Get items request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting items: %s", e)
            return None


    # ══════════════════════════════════════════════════════
    # Meta Data
    # ══════════════════════════════════════════════════════

    def get_metadata(self):
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/$metadata", verify=False, timeout=TIMEOUT)

        if resp.status_code == 200:
            return resp.text

        return None

    # ══════════════════════════════════════════════════════
    # Sales Order
    # ══════════════════════════════════════════════════════
    def get_sales_orders(self, top: int = 1000) -> Optional[Dict]:
        """Sample"""
        if not self.is_authenticated:
            if not self.login():
                return None

        try:
            url = f"{self.base_url}/Orders?$filter=DocEntry eq 1"

            response = self.session.get(url, verify=False, timeout=TIMEOUT)

            if response.status_code == 200:
                return response.json()
            else:
                return None

        except requests.RequestException as e:
            logger.exception("Get Sales Orders request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting Sales Orders: %s", e)
            return None

    def get_all_sales_orders(self, top: int = 10000, skip: int = 0) -> Optional[Dict]:
        if not self.is_authenticated:
            self.ensure_session()
            if not self.login():
                return None

        listsOfDeliveries = []

        try:
            url = f"{self.base_url}/Orders?$select=DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal&$top={top}"

            while url:
                response = self.session.get(url, verify=False, timeout=TIMEOUT)

                if response.status_code != 200:
                    logger.debug("Get Sales Orders failed: status=%s", response.status_code)
                    break

                data = response.json()

                listsOfDeliveries.extend(data.get("value", []))

                url = data.get("@odata.nextLink")

                if url and not url.startswith("http"):
                    url = f"{self.base_url}/{url}"

            return listsOfDeliveries

        except requests.RequestException as e:
            logger.exception("Get Sales Orders request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting delivery orders: %s", e)
            return None

    def get_sales_order_by_id(self, id: int = 0, increment = False, decrement = False, last = False, first = False) -> Optional[Dict]:
        if not self.is_authenticated:
            if not self.login():
                return None

        try:
            if increment:
                id = int(id) + 1
            elif decrement:
                id = int(id) - 1

            if last:
                url = f"{self.base_url}/Orders?$orderby=DocEntry desc&$top=1"

            elif first:
                url = f"{self.base_url}/Orders?$orderby=DocEntry asc&$top=1"

            else:
                url = f"{self.base_url}/Orders({id})"

            response = self.session.get(url, verify=False, timeout=TIMEOUT)

            if response.status_code == 200:

                data = response.json()

                if first or last:
                    if data.get("value"):
                        return data["value"][0]
                    return None

                return response.json()

                # sales_person_code = delivery_note.get('SalesPersonCode', 1)
                # sales_rep_url = f"{self.base_url}/SalesPersons?$filter=SlpCode eq '{sales_person_code}'"
                # sales_resp = self.session.get(sales_rep_url, verify=False, timeout=TIMEOUT)
                #
                # if sales_resp.status_code == 200:
                #     print(sales_rep.json())
                #     sales_rep = sales_resp.json().get('value', [])
                #     sales_rep_info = sales_rep[0] if sales_rep else {}
                #     print(delivery_note.sales_rep_info)

                # return delivery_note

                # else:
                #     sales_rep_info = {}
                #     print("ELSE")
                #     return delivery_note

            logger.debug("Get Sales Order failed: status=%s", response.status_code)
            return None
        except requests.RequestException as e:
            logger.exception("Get Sales Order request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting Sales order: %s", e)
            return None

    def get_first_sales_order(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/Orders", verify=False, params={"$orderby": "DocEntry asc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def get_last_sales_order(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/Orders", verify=False, params={"$orderby": "DocEntry desc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def get_adjacent_sales_order(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        op = "gt" if direction == "next" else "lt"
        order = "asc" if direction == "next" else "desc"
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/Orders", verify=False,
            params={
                "$filter": f"DocEntry {op} {doc_entry}",
                "$orderby": f"DocEntry {order}",
                "$top": 1
            }
        )

        logger.debug("Get Sales Order failed: status=%s", resp)

        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def create_sales_order(self, payload: Dict) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.post(f"{self.base_url}/Orders", json=payload, verify=False, timeout=TIMEOUT)

        if resp and resp.status_code == 201:
            return {"status": resp.status_code, "result": resp.json()}

        logger.warning("Create sales order failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', ''))
        return {"status": resp.status_code, "result": resp.json()}

    def update_sales_order(self, doc_entry: int, payload: Dict) -> bool:
        resp = self._patch(f"Orders({doc_entry})", payload)
        return resp is not None and resp.status_code == 204

    def close_sales_order(self, doc_entry: int) -> bool:
        resp = self._post(f"Orders({doc_entry})/Close", {})
        return resp is not None and resp.status_code == 204

    # ══════════════════════════════════════════════════════
    # DELIVERIES
    # ══════════════════════════════════════════════════════

    def get_open_orders(self):
        if not self.is_authenticated:
            self.login()

        try:
            url = f"https://sap-server:50000/b1s/v2/Orders?$filter=DocumentStatus eq 'bost_Open'&$orderby=DocEntry desc"

            response = self.session.get(url, verify=False, timeout=TIMEOUT)
            if response.status_code == 200:
                data = response.json().get("value", [])

            return data

        except Exception as e:
            return  e


    def get_deliveries(self, top: int = 10_000):

        if not self.is_authenticated:
            self.login()

        deliveries = []

        try:
            url = (
                 f"{self.base_url}/DeliveryNotes?"
                 f"$select=DocEntry,DocNum,DocDate,DocDueDate,NumAtCard,CardCode,CardName,DocumentStatus,DocTotal,DocumentLines"
                 f"&$top={top}"
            )

            # while url:
            response = self.session.get(url, verify=False, timeout=TIMEOUT)

            if response.status_code != 200:
                logger.debug("Get Delivery Orders failed: status=%s", response.status_code)
                return {"status": response.status_code, "result": []}

            data = response.json()
            rows = data.get("value", [])

            for d in rows:
                total_weight = 0
                picklist_id_number = 0
                for line in d.get("DocumentLines", []):
                    weight = line.get("Weight1")

                    if line.get("PickListIdNumber") is not None:
                        picklist_id_number = line.get("PickListIdNumber")

                    total_weight += weight

                d["TotalWeight"] = total_weight
                d["PickListIdNumber"] = picklist_id_number
                del d["DocumentLines"]
                deliveries.append(d)

                url = data.get("@odata.nextLink")

                if url and not url.startswith("http"):
                    url = f"{self.base_url}/{url}"

            return deliveries

        except requests.RequestException as e:
            return {"status": response.status_code, "result": None}


    def get_all_deliveries_by_market(self, search: str = '') -> Optional[list]:
        if not self.is_authenticated:
            self.login()

        markets = self.get_markets(search)
        business_partners = self.get_business_partners()
        deliveries = self.get_all_deliveries()

        if not markets or not business_partners or not deliveries:
            return None

        if isinstance(markets, dict):
            market_codes = set(markets.keys())
        else:
            market_codes = {m["Code"] for m in markets if "Code" in m}

        bps_in_market = {bp["CardCode"] for bp in business_partners if bp.get("GroupCode") in market_codes}

        data = [d for d in deliveries if d.get("CardCode") in bps_in_market]

        return data

    def get_all_deliveries(self, top: int = 10_000, search: str = '') -> Optional[Dict]:

        if not self.is_authenticated:
            self.login()

        deliveries = []

        try:
            url = (
                f"{self.base_url}/DeliveryNotes?"
                f"$select=DocEntry,DocNum,DocDate,DocDueDate,NumAtCard,CardCode,CardName,DocumentStatus,DocTotal,DocumentLines"
                f"&$top={top}"
            )

            while url:
                response = self.session.get(url, verify=False, timeout=TIMEOUT)

                if response.status_code != 200:
                    logger.debug("Get Delivery Orders failed: status=%s", response.status_code)
                    return {"status": response.status_code, "result": []}

                data = response.json()
                rows = data.get("value", [])

                for d in rows:
                    total_weight = 0
                    picklist_id_number = 0
                    for line in d.get("DocumentLines", []):
                        weight = line.get("Weight1")

                        if line.get("PickListIdNumber") is not None:
                            picklist_id_number = line.get("PickListIdNumber")

                        total_weight += weight

                    d["TotalWeight"] = total_weight
                    d["PickListIdNumber"] = picklist_id_number
                    del d["DocumentLines"]
                    deliveries.append(d)

                    url = data.get("@odata.nextLink")

                    if url and not url.startswith("http"):
                        url = f"{self.base_url}/{url}"

            return deliveries

        except requests.RequestException as e:
            return {"status": response.status_code, "result": None}


    def get_deliveries_by_market(self, search: str = ''):
        if not self.is_authenticated:
            self.login()

        try:
            markets = self.get_markets()

            url = f"{self.base_url}/DeliveryNotes?$select=DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocumentStatus,DocumentLines,DocTotal&$top={top}"

            while url:
                response = self.session.get(url, verify=False, timeout=TIMEOUT)

                if response.status_code != 200:
                    logger.debug("Get Delivery Orders failed: status=%s", response.status_code)
                    break

                data = response.json()
                rows = data.get("value", [])

                for d in rows:
                    d["BPDetails"] = self.get_business_partners(search=d.get("CardCode", ""))
                    deliveries.append(d)

                url = data.get("@odata.nextLink")

                if url and not url.startswith("http"):
                    url = f"{self.base_url}/{url}"

            return deliveries

        except requests.RequestException as e:
            logger.exception("Get delivery orders request failed: %s", e)
            return None

    def get_delivery_by_id(self, id: int = 0, increment = False, decrement = False) -> Optional[Dict]:
        if not self.is_authenticated:
            if not self.login():
                return None

        try:
            if increment:
                id = int(id) + 1
            elif decrement:
                id = int(id) - 1

            url = f"{self.base_url}/DeliveryNotes({id})"
            response = self.session.get(url, verify=False, timeout=TIMEOUT)

            if response.status_code == 200:
                data = response.json()

                sales_person_code = data.get('SalesPersonCode', 1)
                sales_rep_url = f"{self.base_url}/SalesPersons?$filter=SalesEmployeeCode eq {sales_person_code}"
                sales_resp = self.session.get(sales_rep_url, verify=False, timeout=TIMEOUT)

                if sales_resp.status_code == 200:
                    sales_rep = sales_resp.json()
                    sales_val = sales_rep.get('value', [])

                    data["SalesPersonDetails"] = sales_val[0]

                    return data

                else:
                    sales_rep_info = {}
                    return data


            return None
        except requests.RequestException as e:
            logger.exception("Get delivery order request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting delivery order: %s", e)
            return None

    def get_first_delivery(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()
        try:

            response = self.session.get(f"{self.base_url}/DeliveryNotes", verify=False,
                                    params={"$orderby": "DocEntry asc", "$top": 1})

            if response and response.status_code == 200:
                data = response.json().get("value", [])

                for d in data:
                    sales_person_code = d.get('SalesPersonCode', 1)
                    sales_rep_url = f"{self.base_url}/SalesPersons?$filter=SalesEmployeeCode eq {sales_person_code}"
                    sales_resp = self.session.get(sales_rep_url, verify=False, timeout=TIMEOUT)
                    if sales_resp.status_code == 200:
                        sales_rep = sales_resp.json()
                        sales_val = sales_rep.get('value', [])

                        d["SalesPersonDetails"] = sales_val[0]

                return data

                # return None

            return None

        except requests.RequestException as e:
            logger.exception("Get delivery order request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting delivery order: %s", e)
            return None


    def get_last_delivery(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/DeliveryNotes", verify=False, params={"$orderby": "DocEntry desc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def get_adjacent_delivery(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        op, order = ("gt", "asc") if direction == "next" else ("lt", "desc")

        resp = self.session.get(f"{self.base_url}/DeliveryNotes", verify=False,
            params={
                "$filter": f"DocEntry {op} {doc_entry}",
                "$orderby": f"DocEntry {order}",
                "$top": 1
            }
        )

        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def create_delivery_from_sales_order(self, sales_order_doc_entry: int) -> Optional[Dict]:
        """
        Create a delivery note from a sales order.
        lines: list of dicts with BaseEntry, BaseLine, BaseType=17, Quantity
        """
        so = self.get_sales_order_by_id(sales_order_doc_entry)
        if not so:
            return None

        doc_lines = []
        for i, line in enumerate(so.get("DocumentLines", [])):

            if line["LineStatus"] != "bost_Open":
                continue

            if line["OpenQuantity"] <= 0:
                continue

            doc_lines.append({
                "ItemCode": line["ItemCode"],
                "Quantity": line["OpenQuantity"],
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

    # ══════════════════════════════════════════════════════
    # PickLists
    # ══════════════════════════════════════════════════════
    def get_all_pick_lists(self, top: int = 100) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        listsOfPickLists = []

        try:
            url = f"{self.base_url}/PickLists?$select=Absoluteentry,Name,PickDate,OwnerCode,ObjectType,PickListsLines"

            while url:
                response = self.session.get(url, verify=False, timeout=TIMEOUT)

                if response.status_code != 200:
                    logger.debug("Get PickLists failed: status=%s", response.status_code)
                    break

                data = response.json()

                listsOfPickLists.extend(data.get("value", []))

                url = data.get("@odata.nextLink")

                if url and not url.startswith("http"):
                    url = f"{self.base_url}/{url}"

            return listsOfPickLists

        except requests.RequestException as e:
            logger.exception("Get delivery orders request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting delivery orders: %s", e)
            return None

    def get_pick_list_by_id(self, absolute_entry: int) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/PickLists({absolute_entry})", verify=False, timeout=TIMEOUT)
        data = None

        if resp and resp.status_code == 200:
            data = resp.json()

        if not data:
            return None

        for line in data.get("PickListsLines", []):
            order_entry = line.get("OrderEntry")
            order_row_id = line.get("OrderRowID")

            if not order_entry or order_row_id is None:
                continue

            so_resp = self.session.get(
                f"{self.base_url}/Orders({order_entry})",
                verify=False,
                params={"$select": "DocumentLines"},
                timeout=TIMEOUT
            )

            if so_resp and so_resp.status_code == 200:
                so_data = so_resp.json()
                so_lines = so_data.get("DocumentLines", [])

                matched_line = next(
                    (l for l in so_lines if int(l.get("LineNum", -1)) == int(order_row_id)),
                    None
                )

                if matched_line:
                    line["ItemCode"] = matched_line.get("ItemCode")
                    line["ItemDescription"] = matched_line.get("ItemDescription")
                    line["UnitPrice"] = matched_line.get("UnitPrice") or matched_line.get("Price")
                    line["Quantity"] = matched_line.get("Quantity")
                    line["WarehouseCode"] = matched_line.get("WarehouseCode")

        return data


    # def get_picklists_release(self):
    #     self.ensure_session()
    #
    #     try:
    #         url = (
    #             f"{self.base_url}/PickLists"
    #             f"?$filter=Status eq 'ps_Released'"
    #             f"&$orderby=Absoluteentry desc"
    #         )
    #
    #         resp = self.session.get(url, verify=False, timeout=TIMEOUT)
    #         if resp.status_code == 200:
    #             return JSONResponse(resp.json())
    #         return JSONResponse({"results": [], "error": f"SAP {resp.status_code}"}, status_code=resp.status_code)
    #     except Exception as e:
    #         return JSONResponse({"results": [], "error": str(e)}, status_code=500)

    def get_picklists_release(self) -> Optional[Dict]:
        self.ensure_session()

        url = (
            f"{self.base_url}/PickLists"
            f"?$filter=Status eq 'ps_Released'"
            f"&$orderby=Absoluteentry desc"
        )

        resp = self.session.get(
            url,
            verify=False,
            timeout=TIMEOUT
        )

        if resp.status_code != 200:
            return resp.json()

        picklists = resp.json().get("value", [])

        order_entries = set()

        for p in picklists:
            for ln in p.get("PickListsLines", []):
                if ln.get("OrderEntry"):
                    order_entries.add(ln["OrderEntry"])

        orders = {}

        for entry in order_entries:

            so_resp = self.session.get(
                f"{self.base_url}/Orders({entry})",
                params={
                    "$select": "DocNum,CardCode,CardName,SalesPersonCode,DocumentLines",
                },
                verify=False,
                timeout=TIMEOUT
            )

            if so_resp.status_code != 200:
                continue

            orders[entry] = so_resp.json()

        for pick in picklists:

            for line in pick.get("PickListsLines", []):

                order_entry = line.get("OrderEntry")
                row_id = line.get("OrderRowID")

                so = orders.get(order_entry)

                if not so:
                    continue

                # header info
                line["DocNum"] = so.get("DocNum")
                line["CardCode"] = so.get("CardCode")
                line["CardName"] = so.get("CardName")
                line["SalesEmployee"] = so.get("SalesPersonCode")

                so_line = next(
                    (
                        l for l in so.get("DocumentLines", [])
                        if int(l.get("OrderRowID", -1)) == int(row_id)
                    ),
                    None
                )

                if not so_line:
                    continue

                # line details
                line["ItemCode"] = so_line.get("ItemCode")
                line["Description"] = so_line.get("ItemDescription")
                line["WarehouseCode"] = so_line.get("WarehouseCode")
                line["UoMCode"] = so_line.get("UoMCode")
                line["OpenQty"] = so_line.get("OpenQuantity")
                line["PickQty"] = line.get("ReleasedQuantity")

        # return { "pick": picklists, "ord": orders }
        return picklists

    def get_adjacent_pick_list(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        op, order = ("gt", "asc") if direction == "next" else ("lt", "desc")

        resp = self.session.get(
            f"{self.base_url}/PickLists",
            verify=False,
            params={
                "$filter": f"Absoluteentry {op} {doc_entry}",
                "$orderby": f"Absoluteentry {order}",
                "$top": 1
            },
            timeout=TIMEOUT
        )

        data = None

        if resp and resp.status_code == 200:
            data = resp.json().get('value', [])
            data = data[0] if data else None

        if not data:
            return None

        for line in data.get("PickListsLines", []):
            order_entry = line.get("OrderEntry")
            order_row_id = line.get("OrderRowID")

            if order_entry is None:
                continue

            so_resp = self.session.get(
                f"{self.base_url}/Orders({order_entry})",
                verify=False,
                params={
                    "$select": "DocumentLines"
                },
                timeout=TIMEOUT
            )

            if so_resp and so_resp.status_code == 200:
                so_data = so_resp.json()
                so_lines = so_data.get("DocumentLines", [])

                matched_line = next(
                    (
                        l for l in so_lines
                        if int(l.get("LineNum", -1)) == int(order_row_id)
                    ),
                    None
                )

                if matched_line:
                    line["ItemCode"] = matched_line.get("ItemCode")
                    line["ItemDescription"] = matched_line.get("ItemDescription")
                    line["UnitPrice"] = matched_line.get("UnitPrice") or matched_line.get("Price")
                    line["Quantity"] = matched_line.get("Quantity")
                    line["WarehouseCode"] = matched_line.get("WarehouseCode")

        return data

    def get_first_pick_list(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/PickLists", verify=False,
                                params={"$orderby": "Absoluteentry asc", "$top": 1}, timeout=TIMEOUT)

        data = None
        if resp and resp.status_code == 200:
            data = resp.json().get('value', [])
            data = data[0] if data else None

        for line in data.get("PickListsLines", []):
            order_entry = line.get("OrderEntry")
            order_row_id = line.get("OrderRowID")

            if order_entry is None:
                continue

            so_resp = self.session.get(
                f"{self.base_url}/Orders({order_entry})",
                verify=False,
                params={
                    "$select": "DocumentLines"
                },
                timeout=TIMEOUT
            )

            if so_resp and so_resp.status_code == 200:
                so_data = so_resp.json()
                so_lines = so_data.get("DocumentLines", [])

                matched_line = next(
                    (
                        l for l in so_lines
                        if int(l.get("LineNum", -1)) == int(order_row_id)
                    ),
                    None
                )

                if matched_line:
                    line["ItemCode"] = matched_line.get("ItemCode")
                    line["ItemDescription"] = matched_line.get("ItemDescription")
                    line["UnitPrice"] = matched_line.get("UnitPrice") or matched_line.get("Price")
                    line["Quantity"] = matched_line.get("Quantity")
                    line["WarehouseCode"] = matched_line.get("WarehouseCode")

        return data

    def get_last_pick_list(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/PickLists", verify=False,
                                params={"$orderby": "Absoluteentry desc", "$top": 1})
        data = None
        if resp and resp.status_code == 200:
            data = resp.json().get('value', [])
            data = data[0] if data else None

        for line in data.get("PickListsLines", []):
            order_entry = line.get("OrderEntry")
            order_row_id = line.get("OrderRowID")

            if order_entry is None:
                continue

            so_resp = self.session.get(
                f"{self.base_url}/Orders({order_entry})",
                verify=False,
                params={
                    "$select": "DocumentLines"
                },
                timeout=TIMEOUT
            )

            if so_resp and so_resp.status_code == 200:
                so_data = so_resp.json()
                so_lines = so_data.get("DocumentLines", [])

                matched_line = next(
                    (
                        l for l in so_lines
                        if int(l.get("LineNum", -1)) == int(order_row_id)
                    ),
                    None
                )

                if matched_line:
                    line["ItemCode"] = matched_line.get("ItemCode")
                    line["ItemDescription"] = matched_line.get("ItemDescription")
                    line["UnitPrice"] = matched_line.get("UnitPrice") or matched_line.get("Price")
                    line["Quantity"] = matched_line.get("Quantity")
                    line["WarehouseCode"] = matched_line.get("WarehouseCode")

        return data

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
        resp = self.session.post(f"{self.base_url}/PickLists", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create pick list failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', ''))
        return None

    def release_pick_list(self, absolute_entry: int) -> bool:
        """Release a pick list so items can be picked."""
        resp = self.session.patch(f"{self.base_url}PickLists({absolute_entry})", {"Status": "plsReleased"})
        return resp is not None and resp.status_code == 204


    # ══════════════════════════════════════════════════════
    # A/R Invoices
    # ══════════════════════════════════════════════════════
    def get_all_invoices(self, top: int = 10000) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        listsOfInvoices = []

        try:
            url = f"{self.base_url}/Invoices?$top={top}"

            while url:
                response = self.session.get(url, verify=False, timeout=TIMEOUT)
                # ?$select = Absoluteentry, Name, PickDate, OwnerCode, ObjectType, PickListsLines
                if response.status_code != 200:
                    logger.debug("Get Invoices failed: status=%s", response.status_code)
                    break

                data = response.json()

                listsOfInvoices.extend(data.get("value", []))

                url = data.get("@odata.nextLink")

                if url and not url.startswith("http"):
                    url = f"{self.base_url}/{url}"

            return listsOfInvoices

        except requests.RequestException as e:
            logger.exception("Get Invoices request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting Invoices: %s", e)
            return None

    def get_invoices_by_id(self, id: int) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/Invoices({id})", verify=False, timeout=TIMEOUT)

        data = None
        if resp or resp.status_code == 200:
            data = resp.json()

        return  data

    def get_adjacent_invoices(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        order = "asc" if direction == "next" else "desc"
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/Invoices", verify=False,
            params={
                "$filter": f"DocEntry eq {doc_entry}",
                "$orderby": f"DocEntry {order}",
                "$top": 1
            },
            timeout=TIMEOUT
        )

        data = None
        if resp and resp.status_code == 200:
            data = resp.json().get('value', [])
            data = data[0] if data else None

        return data

    def get_first_invoices(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/Invoices", verify=False,
                                params={"$orderby": "DocEntry asc", "$top": 1}, timeout=TIMEOUT)

        data = None
        if resp and resp.status_code == 200:
            data = resp.json().get('value', [])
            data = data[0] if data else None

        return data

    def get_last_invoices(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/Invoices", verify=False,
                                params={"$orderby": "DocEntry desc", "$top": 1}, timeout=TIMEOUT)

        data = None
        if resp and resp.status_code == 200:
            data = resp.json().get('value', [])
            data = data[0] if data else None

        return data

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

    # ══════════════════════════════════════════════════════
    # Credit Memos (A/R Credit Notes)
    # ══════════════════════════════════════════════════════

    def get_all_credit_memos(self, top: int = 100) -> Optional[Dict]:
        resp = self.session.get(
                f"{self.base_url}/SelfCreditMemos",
                params={"$top": top},
                verify=False,
                timeout=TIMEOUT)

        data = {}
        if resp.status_code == 200:
            data = resp.json() or {}

        return data

    def get_credit_memo_by_id(self, doc_entry: int) -> Optional[Dict]:

        resp = self.session.get(f"{self.base_url}/SelfCreditMemos({doc_entry})", verify=False, timeout=TIMEOUT)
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

    def get_all_debit_memos(self, top: int = 100) -> Optional[Dict]:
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
    def get_business_partners(self, top: int = 2000, skip: int = 0, search: str = "") -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        business_partners = []
        try:
            salespersons = self.get_sales_persons().get('value', {})
            sales_map = {s["SalesEmployeeCode"]: s for s in salespersons}

            marketgroup = self.get_markets()

            url = f"{self.base_url}/BusinessPartners?$select=CardCode,CardName,Address,Phone1,FederalTaxID,CurrentAccountBalance,SalesPersonCode,GroupCode"

            if search:
                url += f"&$filter=contains(CardName, '{search}') or contains(CardCode, '{search}')"

            while url:
                response = self.session.get(url, verify=False, timeout=TIMEOUT)

                if response.status_code != 200:
                    logger.debug("Get Business Partners failed: status=%s", response.status_code)
                    break

                data = response.json()

                for bp in data.get("value", []):
                    sp_code = bp.get("SalesPersonCode")
                    gp_code = bp.get("GroupCode")

                    bp["salesEmployeeDetails"] = sales_map.get(sp_code, {})
                    bp["MarketDetails"] = marketgroup.get(gp_code, 100)
                    business_partners.append(bp)

                url = data.get("@odata.nextLink")

                if url and not url.startswith("http"):
                    url = f"{self.base_url}/{url}"

            return business_partners


        except requests.RequestException as e:
            logger.exception("Get Sales Orders request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting delivery orders: %s", e)
            return None

    def get_markets(self, search: str = '') -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        groupcode = []

        url = f"{self.base_url}/BusinessPartnerGroups"
        if search:
            url += f"?$filter=contains(Name,'{search}')"

        while url:
            resp = self.session.get(url, verify=False, timeout=TIMEOUT)

            if resp.status_code != 200:
                break

            data = resp.json()

            groupcode.extend(data.get("value", []))

            url = data.get("@odata.nextLink")

            if url and not url.startswith("http"):
                url = f"{self.base_url}/{url}"

        if search:
            return groupcode
        else:
            return {m['Code']: m for m in groupcode}

    def get_sales_persons(self) -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        resp = self.session.get(f"{self.base_url}/SalesPersons?$select=SalesEmployeeCode,SalesEmployeeName,Active,Email,U_bds", params={}, verify=False, timeout=TIMEOUT)

        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def sales_employee_by_id(self, id: int = 0, select: str = "") -> Optional[Dict]:
        if not self.is_authenticated:
            self.login()

        params = {
            "$filter": f"SalesEmployeeCode eq {id}",
            "$select": select
        }

        resp = self.session.get(f"{self.base_url}/SalesPersons", verify=False, params=params, timeout=TIMEOUT)
        if resp and resp.status_code == 200:
            return resp.json().get('value', {})

        return {"SalesEmployeeCode": 0, "SalesEmployeeName": "No Sales Employee"}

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

    def get_warehouses(self) -> Optional[Dict]:
        return self._fetch_all("Warehouses", select="WarehouseCode,WarehouseName", top=100)

    def get_tax_codes(self) -> Optional[Dict]:
        return self._fetch_all("VatGroups", select="Code,Name,VatGroups", top=100)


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

    def _fetch_related_documents(self, endpoint: str, base_entry: int, base_type: int) -> Optional[Dict]:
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