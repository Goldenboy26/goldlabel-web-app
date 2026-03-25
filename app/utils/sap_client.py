from typing import Optional, Dict, Any, List
import threading
import requests
import logging
import json as _json
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import urllib3

from app.core.config import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
logger = logging.getLogger(__name__)

TIMEOUT = 60

# ── Simple in-process cache (TTL = 60 s) ──────────────────────────────────
# SAP Service Layer is the bottleneck — avoid hammering it on every page load.
# Cache is keyed by (method_name, args).  Call sap_client.invalidate_cache()
# after any write operation (create/update/close) to force a fresh fetch.
_CACHE_TTL = 60          # seconds
_cache: Dict[str, Any]  = {}   # key → (expires_at, data)
_cache_lock = threading.Lock()


def _cache_get(key: str):
    with _cache_lock:
        entry = _cache.get(key)
        if entry and time.time() < entry[0]:
            return entry[1]
        return None


def _cache_set(key: str, data: Any):
    with _cache_lock:
        _cache[key] = (time.time() + _CACHE_TTL, data)


def _cache_clear(prefix: str = ""):
    with _cache_lock:
        if prefix:
            keys = [k for k in _cache if k.startswith(prefix)]
            for k in keys:
                del _cache[k]
        else:
            _cache.clear()

SELECT_ORDERS = "DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocumentStatus"
SELECT_DELIVERIES = "DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocumentStatus"


class SAPClient:
    """
    Thread-safe SAP B1 Service Layer client.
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
                    data = response.json()
                    session_id = data.get("SessionId", "")
                    if session_id:
                        self.session.cookies.set("B1SESSION", session_id)
                    self.is_authenticated = True
                    logger.info("SAP login successful")
                    return True
                logger.warning("SAP login failed: %s %s", response.status_code, response.text[:200])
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
                self.session = None
        except Exception:
            pass
        return True

    def ensure_authenticated(self) -> bool:
        if not self.is_authenticated:
            return self.login()
        return True

    # ──────────────────────────────────────────────
    # Core HTTP helpers
    # ──────────────────────────────────────────────

    def _get(self, path: str, params: Optional[Dict] = None) -> Optional[requests.Response]:
        if not self.ensure_authenticated():
            return None
        try:
            url = f"{self.base_url}/{path.lstrip('/')}"
            resp = self.session.get(url, params=params, timeout=TIMEOUT)
            if resp.status_code == 401:
                logger.info("Session expired, re-logging in…")
                self.is_authenticated = False
                if self.login():
                    resp = self.session.get(url, params=params, timeout=TIMEOUT)
            return resp
        except requests.RequestException as e:
            logger.exception("SAP GET %s failed: %s", path, e)
            return None

    def _post(self, path: str, payload: Dict) -> Optional[requests.Response]:
        if not self.ensure_authenticated():
            return None
        try:
            url = f"{self.base_url}/{path.lstrip('/')}"
            resp = self.session.post(url, json=payload, timeout=TIMEOUT)
            if resp.status_code == 401:
                self.is_authenticated = False
                if self.login():
                    resp = self.session.post(url, json=payload, timeout=TIMEOUT)
            return resp
        except requests.RequestException as e:
            logger.exception("SAP POST %s failed: %s", path, e)
            return None

    def _patch(self, path: str, payload: Dict) -> Optional[requests.Response]:
        if not self.ensure_authenticated():
            return None
        try:
            url = f"{self.base_url}/{path.lstrip('/')}"
            resp = self.session.patch(url, json=payload, timeout=TIMEOUT)
            if resp.status_code == 401:
                self.is_authenticated = False
                if self.login():
                    resp = self.session.patch(url, json=payload, timeout=TIMEOUT)
            return resp
        except requests.RequestException as e:
            logger.exception("SAP PATCH %s failed: %s", path, e)
            return None

    def _fetch_all(self, endpoint: str, select: str = "", extra_params: Optional[Dict] = None, top: int = 100) -> List[Dict]:
        results = []
        if not self.ensure_authenticated():
            return results

        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        params: Dict = {"$top": top}
        if select:
            params["$select"] = select
        if extra_params:
            params.update(extra_params)

        try:
            while url:
                if params:
                    resp = self.session.get(url, params=params, timeout=TIMEOUT)
                    params = None
                else:
                    resp = self.session.get(url, timeout=TIMEOUT)

                if resp.status_code == 401:
                    self.is_authenticated = False
                    if not self.login():
                        break
                    continue

                if resp.status_code != 200:
                    logger.warning("_fetch_all %s → %s %s", endpoint, resp.status_code, resp.text[:200])
                    break

                data = resp.json()
                results.extend(data.get("value", []))

                next_link = data.get("@odata.nextLink")
                if next_link:
                    # SAP SL v2 may return percent-encoded nextLinks (e.g. %24skip instead of $skip)
                    # which SAP then ignores as query params, causing the same page to be returned
                    # repeatedly.  urllib.parse.unquote fixes this.
                    import urllib.parse
                    next_link = urllib.parse.unquote(next_link)
                    url = next_link if next_link.startswith("http") else f"{self.base_url}/{next_link.lstrip('/')}"
                else:
                    url = None

        except Exception as e:
            logger.exception("_fetch_all %s error: %s", endpoint, e)

        return results

    # ══════════════════════════════════════════════════════
    # Sales Orders
    # ══════════════════════════════════════════════════════

    def get_all_sales_orders(self, top: int = 2000) -> List[Dict]:
        # OPTIMIZATION: wrap in 60-second cache — SAP SL is slow; avoid
        # re-fetching on every page load.
        cache_key = f"all_sales_orders:{top}"
        cached = _cache_get(cache_key)
        if cached is not None:
            logger.debug("get_all_sales_orders → cache hit (%d records)", len(cached))
            return cached

        data = self._fetch_all(
            "Orders",
            select=SELECT_ORDERS,
            extra_params={"$orderby": "DocEntry desc"},
            top=top,
        )
        _cache_set(cache_key, data)
        return data

    def get_open_orders_no_picklist(self) -> List[Dict]:
        """
        Open Sales Orders that have NO pick list of any status assigned to them.
        Used by the Sales Orders page to show orders still waiting to be picked.

        Strategy:
          1. Fetch all open orders (DocumentStatus = bost_Open).
          2. Fetch ALL pick lists (without $select — PickListsLines is a nav prop),
             collect every OrderEntry they reference.
          3. Return only orders whose DocEntry is NOT in the picklist set.

        OPTIMIZATION: both calls are cached for 60 s.
        """
        cache_key = "open_orders_no_picklist"
        cached = _cache_get(cache_key)
        if cached is not None:
            logger.debug("get_open_orders_no_picklist → cache hit (%d records)", len(cached))
            return cached

        # 1. All open orders — only the columns the list page needs
        orders = self._fetch_all(
            "Orders",
            select=SELECT_ORDERS,
            extra_params={
                "$filter": "DocumentStatus eq 'bost_Open'",
                "$orderby": "DocEntry desc",
            },
            top=2000,
        )

        # 2. All pick list order references (any status).
        # PickListsLines is a navigation property — MUST NOT be in $select.
        pick_lists = self._fetch_all("PickLists", top=500)

        picked_order_entries: set = set()
        for pl in pick_lists:
            for ln in pl.get("PickListsLines", []):
                oe = ln.get("OrderEntry")
                if oe is not None:
                    picked_order_entries.add(int(oe))

        # 3. Filter out orders already in a pick list
        result = [o for o in orders if int(o.get("DocEntry", -1)) not in picked_order_entries]
        _cache_set(cache_key, result)
        return result

    def get_open_orders(self, page: int = 1, page_size: int = 50) -> Dict:
        # ── 1. Fetch ALL open Sales Orders ──────────────────────────────
        # NOTE: SAP B1 SL does NOT support $expand on collection endpoints —
        # passing $expand=DocumentLines to Orders?$filter=... → 400 error.
        # Fix: fetch slim order list first (with $select for speed), then
        # fetch each order individually (single-entity DOES return DocumentLines).
        slim_orders = self._fetch_all(
            "Orders",
            extra_params={
                "$filter": "DocumentStatus eq 'bost_Open'",
                "$orderby": "DocEntry desc",
                "$select": "DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocumentStatus",
            },
            top=2000,
        )

        # Fetch full document (with DocumentLines) for each open order
        orders: List[Dict] = []
        for slim in slim_orders:
            entry = slim.get("DocEntry")
            if not entry:
                continue
            resp = self._get(f"Orders({entry})")
            if resp and resp.status_code == 200:
                orders.append(resp.json())
            else:
                orders.append(slim)  # fallback: slim order, DocumentLines will be empty

        # ── 2. Build released-qty map ────────────────────────────────────
        released_map: Dict = {}
        try:
            # FIX: PickListsLines is a nav property — $select silently empties it.
            # Use _fetch_all without $select, paginate fully.
            # Exclude both Released and Picked pick list lines from open orders
            # (SAP does not reduce OpenQuantity until Delivery is posted)
            pl_list = self._fetch_all(
                "PickLists",
                extra_params={"$filter": "Status eq 'ps_Released' or Status eq 'ps_Picked'"},
                top=200,
            )
            if pl_list is not None:
                for pl in pl_list:
                    for ln in pl.get("PickListsLines", []):
                        oe = ln.get("OrderEntry")
                        rid = ln.get("OrderRowID")
                        qty = float(ln.get("ReleasedQuantity") or 0)
                        if oe is not None and rid is not None and qty > 0:
                            key = (int(oe), int(rid))
                            released_map[key] = released_map.get(key, 0.0) + qty
        except Exception as e:
            logger.warning("get_open_orders: could not build released map: %s", e)

        # ── 3. Subtract reserved qty; drop fully-covered lines ───────────
        pickable_orders: List[Dict] = []
        for order in orders:
            filtered_lines = []
            for line in order.get("DocumentLines", []):
                if line.get("LineStatus") and line["LineStatus"] != "bost_Open":
                    continue

                oe = order.get("DocEntry")
                rid = line.get("LineNum")
                original_open = float(line.get("OpenQuantity") or 0)

                if oe is not None and rid is not None:
                    reserved = released_map.get((int(oe), int(rid)), 0.0)
                    adjusted = max(0.0, original_open - reserved)
                    line["OpenQuantity"] = adjusted
                    if adjusted <= 0:
                        continue
                elif original_open <= 0:
                    continue

                filtered_lines.append(line)

            if not filtered_lines:
                continue

            order_copy = dict(order)
            order_copy["DocumentLines"] = filtered_lines
            pickable_orders.append(order_copy)

        # ── 4. Flatten to (order, line) pairs for pagination ────────────
        all_line_pairs: List[tuple] = []
        for order in pickable_orders:
            for line in order.get("DocumentLines", []):
                all_line_pairs.append((order, line))

        total_lines = len(all_line_pairs)
        offset = (page - 1) * page_size
        page_pairs = all_line_pairs[offset: offset + page_size]

        # ── 5. Reconstruct compact order list for this page ──────────────
        page_orders_map: Dict[int, Dict] = {}
        for order, line in page_pairs:
            entry = order["DocEntry"]
            if entry not in page_orders_map:
                page_orders_map[entry] = {
                    k: v for k, v in order.items()
                    if k != "DocumentLines"
                }
                page_orders_map[entry]["DocumentLines"] = []
            page_orders_map[entry]["DocumentLines"].append(line)

        return {
            "orders": list(page_orders_map.values()),
            "page": page,
            "page_size": page_size,
            "total_lines": total_lines,
            "has_more": (offset + page_size) < total_lines,
        }

    def _resolve_sales_person(self, data: Dict) -> Dict:
        """Inject SalesPersonName into any SAP document dict that has SalesPersonCode."""
        sp_code = data.get("SalesPersonCode")
        if sp_code and sp_code != -1:
            sp_resp = self._get("SalesPersons", params={"$filter": f"SalesEmployeeCode eq {sp_code}"})
            if sp_resp and sp_resp.status_code == 200:
                sp_list = sp_resp.json().get("value", [])
                data["SalesPersonName"] = sp_list[0].get("SalesEmployeeName", "—") if sp_list else "—"
            else:
                data["SalesPersonName"] = "—"
        else:
            data["SalesPersonName"] = "—"
        return data

    def get_sales_order_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"Orders({doc_entry})")
        if resp and resp.status_code == 200:
            return self._resolve_sales_person(resp.json())
        return None

    def get_first_sales_order(self) -> Optional[Dict]:
        resp = self._get("Orders", params={"$orderby": "DocEntry asc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return self._resolve_sales_person(data[0]) if data else None
        return None

    def get_last_sales_order(self) -> Optional[Dict]:
        resp = self._get("Orders", params={"$orderby": "DocEntry desc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return self._resolve_sales_person(data[0]) if data else None
        return None

    def get_adjacent_sales_order(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        op, order = ("gt", "asc") if direction == "next" else ("lt", "desc")
        resp = self._get("Orders", params={
            "$filter": f"DocEntry {op} {doc_entry}",
            "$orderby": f"DocEntry {order}",
            "$top": 1,
        })
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return self._resolve_sales_person(data[0]) if data else None
        return None

    def create_sales_order(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("Orders", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create SO failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', '')[:300])
        return None

    def update_sales_order(self, doc_entry: int, payload: Dict) -> bool:
        resp = self._patch(f"Orders({doc_entry})", payload)
        return resp is not None and resp.status_code == 204

    def close_sales_order(self, doc_entry: int) -> bool:
        resp = self._post(f"Orders({doc_entry})/Close", {})
        return resp is not None and resp.status_code == 204

    # ══════════════════════════════════════════════════════
    # Deliveries
    # ══════════════════════════════════════════════════════

    def get_deliveries(self, top: int = 500) -> List[Dict]:
        # FIX: DocumentLines is a navigation property — listing it in $select causes SAP to
        # return DocumentLines:[] silently (same root cause as the old get_open_orders bug).
        # Solution: omit $select so the full document (including lines) is returned.
        raw = self._fetch_all(
            "DeliveryNotes",
            extra_params={"$orderby": "DocEntry desc"},
            top=top
        )
        deliveries = []
        for d in raw:
            total_weight = 0
            picklist_id_number = 0
            for line in d.get("DocumentLines", []):
                weight = line.get("Weight1") or 0
                total_weight += weight
                if line.get("PickListIdNumber") is not None:
                    picklist_id_number = line["PickListIdNumber"]
            d["TotalWeight"] = total_weight
            d["PickListIdNumber"] = picklist_id_number
            d.pop("DocumentLines", None)
            deliveries.append(d)
        return deliveries

    def get_delivery_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"DeliveryNotes({doc_entry})")
        if resp and resp.status_code == 200:
            data = resp.json()
            sp_code = data.get("SalesPersonCode", 1)
            sp_resp = self._get("SalesPersons", params={"$filter": f"SalesEmployeeCode eq {sp_code}"})
            if sp_resp and sp_resp.status_code == 200:
                sp_list = sp_resp.json().get("value", [])
                data["SalesPersonDetails"] = sp_list[0] if sp_list else {}
            return data
        return None

    def get_first_delivery(self) -> Optional[Dict]:
        resp = self._get("DeliveryNotes", params={"$orderby": "DocEntry asc", "$top": 1})
        if resp and resp.status_code == 200:
            return resp.json().get("value", [None])[0]
        return None

    def get_last_delivery(self) -> Optional[Dict]:
        resp = self._get("DeliveryNotes", params={"$orderby": "DocEntry desc", "$top": 1})
        if resp and resp.status_code == 200:
            return resp.json().get("value", [None])[0]
        return None

    def get_adjacent_delivery(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        op, order = ("gt", "asc") if direction == "next" else ("lt", "desc")
        resp = self._get("DeliveryNotes", params={
            "$filter": f"DocEntry {op} {doc_entry}",
            "$orderby": f"DocEntry {order}",
            "$top": 1,
        })
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def create_delivery(self, payload: Dict) -> Optional[Dict]:
        """
        Post a Delivery Note to SAP B1.
        Payload must contain:
          CardCode      : customer card code
          DocDate       : delivery date (YYYY-MM-DD)
          DocDueDate    : due date (YYYY-MM-DD)
          DocumentLines : list of lines, each with:
            BaseType  = 17   (Sales Order)
            BaseEntry = DocEntry of the Sales Order
            BaseLine  = LineNum of the SO line (0-based)
            Quantity  = quantity to deliver
            WarehouseCode (optional, defaults to SO line warehouse)
        """
        # ── FIX-B: log exact payload so you can inspect it in the server logs ──
        logger.info(
            "create_delivery payload → %s",
            _json.dumps(payload, default=str)
        )
        resp = self._post("DeliveryNotes", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning(
            "Create delivery failed: %s %s",
            getattr(resp, 'status_code', None),
            getattr(resp, 'text', '')[:500]
        )
        return None

    def create_delivery_from_sales_order(self, sales_order_doc_entry: int) -> Optional[Dict]:
        so = self.get_sales_order_by_id(sales_order_doc_entry)
        if not so:
            return None
        doc_lines = []
        for line in so.get("DocumentLines", []):
            if line.get("LineStatus") != "bost_Open":
                continue
            if (line.get("OpenQuantity") or 0) <= 0:
                continue
            doc_lines.append({
                "BaseType":     17,
                "BaseEntry":    sales_order_doc_entry,
                "BaseLine":     line["LineNum"],
                "Quantity":     line["OpenQuantity"],
                "WarehouseCode": line.get("WarehouseCode", ""),
            })
        payload = {
            "CardCode":   so["CardCode"],
            "DocDate":    so["DocDate"],
            "DocDueDate": so["DocDueDate"],
            "DocumentLines": doc_lines,
        }
        return self.create_delivery(payload)

    # ══════════════════════════════════════════════════════
    # Pick Lists
    # ══════════════════════════════════════════════════════

    def get_all_pick_lists(self, top: int = 100) -> List[Dict]:
        # FIX: PickListsLines is a navigation property — must NOT be in $select
        # Omit select entirely so SAP returns the full picklist including lines.
        return self._fetch_all("PickLists", top=top)

    def get_pick_list_by_id(self, absolute_entry: int) -> Optional[Dict]:
        resp = self._get(f"PickLists({absolute_entry})")
        if not resp or resp.status_code != 200:
            return None
        data = resp.json()
        self._enrich_picklist_lines(data.get("PickListsLines", []))
        return data

    def get_picklists_release(self) -> List[Dict]:
        """
        Return all Released pick lists with lines fully enriched from their SOs.
        Each line gets: ItemCode, Description, WarehouseCode, OpenQty, PickQty,
                        CardCode, CardName, DocNum   ← FIX-A adds CardCode+CardName
        """
        if not self.ensure_authenticated():
            return []

        # FIX: use _fetch_all so we page through ALL released pick lists,
        # not just the first 100 that a bare _get() returns.
        picklists = self._fetch_all(
            "PickLists",
            extra_params={
                "$filter": "Status eq 'ps_Released'",
                "$orderby": "Absoluteentry desc",
            },
            top=100,
        )
        if not picklists and not self.is_authenticated:
            logger.warning("get_picklists_release: SAP auth failed")
            return []

        # ── Collect unique OrderEntry values so we can batch-fetch SOs ──
        order_entries: set = set()
        for pl in picklists:
            for ln in pl.get("PickListsLines", []):
                if ln.get("OrderEntry"):
                    order_entries.add(ln["OrderEntry"])

        # ── Fetch each SO once and cache it ──
        orders: Dict[int, Dict] = {}
        for entry in order_entries:
            # Fetch single-entity SO — DocumentLines are included by default.
            # Do NOT pass $expand on some SAP SL versions it causes 400.
            so_resp = self._get(f"Orders({entry})")
            if so_resp and so_resp.status_code == 200:
                orders[int(entry)] = so_resp.json()
            else:
                logger.warning("get_picklists_release: could not fetch Orders(%s): %s",
                                entry, getattr(so_resp, 'status_code', 'no response'))

        # ── Build cross-picklist reserved-qty map ──────────────────────
        # For each (OrderEntry, OrderRowID), sum ReleasedQuantity across ALL
        # pick lists.  When we display a specific pick list line's OpenQty we
        # subtract ALL other pick lists' reserved qty (not our own) so the
        # "Open Qty" column on the Released tab shows what's actually left.
        cross_reserved: Dict = {}   # (oe, rid) → {pl_abs_entry: qty}
        for pl in picklists:
            pl_id = pl.get("Absoluteentry")
            for ln in pl.get("PickListsLines", []):
                oe  = ln.get("OrderEntry")
                rid = ln.get("OrderRowID")
                qty = float(ln.get("ReleasedQuantity") or 0)
                if oe is not None and rid is not None:
                    key = (int(oe), int(rid))
                    cross_reserved.setdefault(key, {})[pl_id] = qty

        # ── Enrich every pick list line ──
        for pl in picklists:
            pl_id = pl.get("Absoluteentry")
            for ln in pl.get("PickListsLines", []):
                entry  = ln.get("OrderEntry")
                row_id = ln.get("OrderRowID")
                so     = orders.get(int(entry)) if entry is not None else None

                if not so:
                    # Still stamp empties so frontend never gets KeyError
                    ln.setdefault("CardCode",    None)
                    ln.setdefault("CardName",    None)
                    ln.setdefault("DocNum",      None)
                    ln.setdefault("ItemCode",    None)
                    ln.setdefault("Description", None)
                    ln.setdefault("WarehouseCode", None)
                    ln.setdefault("OpenQty",     0)
                    ln.setdefault("PickQty",     ln.get("ReleasedQuantity", 0))
                    continue

                # ── FIX-A: write CardCode + CardName ──
                ln["CardCode"] = so.get("CardCode")
                ln["CardName"] = so.get("CardName")
                ln["DocNum"]   = so.get("DocNum")

                # ── Enrich with the matching SO line ──
                # Primary match: LineNum == OrderRowID (SAP standard)
                doc_lines = so.get("DocumentLines", [])
                so_line = next(
                    (l for l in doc_lines if int(l.get("LineNum", -1)) == int(row_id)),
                    None
                )
                # Fallback: treat OrderRowID as 0-based index into DocumentLines
                if so_line is None and 0 <= int(row_id) < len(doc_lines):
                    so_line = doc_lines[int(row_id)]
                if so_line:
                    ln["ItemCode"]      = so_line.get("ItemCode")
                    ln["Description"]   = so_line.get("ItemDescription")
                    ln["WarehouseCode"] = so_line.get("WarehouseCode")
                    ln["UoMCode"]       = so_line.get("UoMCode")

                    # FIX-E (release tab): OpenQty = SAP OpenQuantity minus
                    # ReleasedQuantity from OTHER released pick lists for the
                    # same SO line (SAP doesn't reduce OpenQuantity until the
                    # delivery is posted).
                    sap_open = float(so_line.get("OpenQuantity") or 0)
                    key = (int(entry), int(row_id))
                    other_reserved = sum(
                        qty for pid, qty in cross_reserved.get(key, {}).items()
                        if pid != pl_id
                    )
                    ln["OpenQty"] = max(0.0, sap_open - other_reserved)
                    ln["PickQty"] = float(ln.get("ReleasedQuantity") or 0)
                else:
                    logger.warning(
                        "get_picklists_release: SO %s has no line with LineNum=%s",
                        entry, row_id
                    )
                    ln.setdefault("ItemCode",    None)
                    ln.setdefault("Description", None)
                    ln.setdefault("WarehouseCode", None)
                    ln.setdefault("OpenQty",     0)
                    ln.setdefault("PickQty",     ln.get("ReleasedQuantity", 0))

        return picklists

    def get_picklists_picked(self) -> List[Dict]:
        """
        Return all Picked (ps_Picked) pick lists, enriched same as release.
        """
        if not self.ensure_authenticated():
            return []

        picklists = self._fetch_all(
            "PickLists",
            extra_params={
                "$filter": "Status eq 'ps_Picked'",
                "$orderby": "Absoluteentry desc",
            },
            top=100,
        )
        if not picklists:
            return []

        # Collect SO entries
        order_entries: set = set()
        for pl in picklists:
            for ln in pl.get("PickListsLines", []):
                if ln.get("OrderEntry"):
                    order_entries.add(ln["OrderEntry"])

        orders: Dict[int, Dict] = {}
        for entry in order_entries:
            so_resp = self._get(f"Orders({entry})")
            if so_resp and so_resp.status_code == 200:
                orders[int(entry)] = so_resp.json()
            else:
                logger.warning("get_picklists_picked: could not fetch Orders(%s): %s",
                                entry, getattr(so_resp, 'status_code', 'no response'))

        for pl in picklists:
            for ln in pl.get("PickListsLines", []):
                entry  = ln.get("OrderEntry")
                row_id = ln.get("OrderRowID")
                so     = orders.get(int(entry)) if entry is not None else None
                if not so:
                    ln.setdefault("CardCode",    None)
                    ln.setdefault("CardName",    None)
                    ln.setdefault("DocNum",      None)
                    ln.setdefault("ItemCode",    None)
                    ln.setdefault("Description", None)
                    ln.setdefault("WarehouseCode", None)
                    ln.setdefault("PickQty",     ln.get("ReleasedQuantity", 0))
                    ln.setdefault("PickedQty",   ln.get("PickedQuantity", 0))
                    continue
                ln["CardCode"] = so.get("CardCode")
                ln["CardName"] = so.get("CardName")
                ln["DocNum"]   = so.get("DocNum")
                doc_lines = so.get("DocumentLines", [])
                so_line = next(
                    (l for l in doc_lines if int(l.get("LineNum", -1)) == int(row_id)),
                    None
                )
                if so_line is None and 0 <= int(row_id) < len(doc_lines):
                    so_line = doc_lines[int(row_id)]
                if so_line:
                    ln["ItemCode"]      = so_line.get("ItemCode")
                    ln["Description"]   = so_line.get("ItemDescription")
                    ln["WarehouseCode"] = so_line.get("WarehouseCode")
                    ln["PickQty"]       = float(ln.get("ReleasedQuantity") or 0)
                    ln["PickedQty"]     = float(ln.get("PickedQuantity")   or 0)
                else:
                    ln.setdefault("ItemCode",    None)
                    ln.setdefault("Description", None)
                    ln.setdefault("WarehouseCode", None)
                    ln.setdefault("PickQty",     ln.get("ReleasedQuantity", 0))
                    ln.setdefault("PickedQty",   ln.get("PickedQuantity", 0))
        return picklists

    def _enrich_picklist_lines(self, lines: List[Dict]) -> None:
        """
        In-place enrichment for single picklist views (detail page).
        FIX-C: also fetches CardCode + CardName from the SO.
        """
        for line in lines:
            entry  = line.get("OrderEntry")
            row_id = line.get("OrderRowID")
            if not entry or row_id is None:
                continue
            # Fetch single SO — DocumentLines included by default; skip $expand.
            so_resp = self._get(f"Orders({entry})")
            if so_resp and so_resp.status_code == 200:
                so = so_resp.json()
                line["CardCode"] = so.get("CardCode")
                line["CardName"] = so.get("CardName")
                line["DocNum"]   = so.get("DocNum")
                so_lines = so.get("DocumentLines", [])
                matched = next(
                    (l for l in so_lines if int(l.get("LineNum", -1)) == int(row_id)),
                    None
                )
                if matched is None and 0 <= int(row_id) < len(so_lines):
                    matched = so_lines[int(row_id)]
                if matched:
                    line["ItemCode"]       = matched.get("ItemCode")
                    line["ItemDescription"] = matched.get("ItemDescription")
                    line["Description"]    = matched.get("ItemDescription")
                    line["UnitPrice"]      = matched.get("UnitPrice") or matched.get("Price")
                    line["Quantity"]       = matched.get("Quantity")
                    line["OpenQty"]        = matched.get("OpenQuantity")
                    line["WarehouseCode"]  = matched.get("WarehouseCode")

    def create_pick_list(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("PickLists", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        logger.warning("Create pick list failed: %s %s", getattr(resp, 'status_code', None), getattr(resp, 'text', '')[:300])
        return None

    def update_pick_list(self, absolute_entry: int, payload: Dict) -> bool:
        resp = self._patch(f"PickLists({absolute_entry})", payload)
        return resp is not None and resp.status_code == 204

    def release_pick_list(self, absolute_entry: int) -> bool:
        resp = self._patch(f"PickLists({absolute_entry})", {"Status": "ps_Released"})
        return resp is not None and resp.status_code == 204

    def close_pick_list(self, absolute_entry: int) -> bool:
        resp = self._patch(f"PickLists({absolute_entry})", {"Status": "ps_Closed"})
        return resp is not None and resp.status_code == 204

    def get_adjacent_pick_list(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        op, order = ("gt", "asc") if direction == "next" else ("lt", "desc")
        resp = self._get("PickLists", params={
            "$filter": f"Absoluteentry {op} {doc_entry}",
            "$orderby": f"Absoluteentry {order}",
            "$top": 1,
        })
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            if data:
                pl = data[0]
                self._enrich_picklist_lines(pl.get("PickListsLines", []))
                return pl
        return None

    def get_first_pick_list(self) -> Optional[Dict]:
        resp = self._get("PickLists", params={"$orderby": "Absoluteentry asc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            if data:
                pl = data[0]
                self._enrich_picklist_lines(pl.get("PickListsLines", []))
                return pl
        return None

    def get_last_pick_list(self) -> Optional[Dict]:
        resp = self._get("PickLists", params={"$orderby": "Absoluteentry desc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            if data:
                pl = data[0]
                self._enrich_picklist_lines(pl.get("PickListsLines", []))
                return pl
        return None

    # ══════════════════════════════════════════════════════
    # A/R Invoices
    # ══════════════════════════════════════════════════════

    def get_all_invoices(self, top: int = 100) -> List[Dict]:
        return self._fetch_all(
            "Invoices",
            select="DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,DocTotal,DocumentStatus",
            top=top
        )

    def get_first_invoice(self) -> Optional[Dict]:
        resp = self._get("Invoices", params={"$orderby": "DocEntry asc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def get_last_invoice(self) -> Optional[Dict]:
        resp = self._get("Invoices", params={"$orderby": "DocEntry desc", "$top": 1})
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def get_invoice_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"Invoices({doc_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def get_adjacent_invoices(self, doc_entry: int, direction: str = "next") -> Optional[Dict]:
        op    = "gt" if direction == "next" else "lt"
        order = "asc" if direction == "next" else "desc"
        resp = self._get("Invoices", params={
            "$filter": f"DocEntry {op} {doc_entry}",
            "$orderby": f"DocEntry {order}",
            "$top": 1,
        })
        if resp and resp.status_code == 200:
            data = resp.json().get("value", [])
            return data[0] if data else None
        return None

    def create_invoice(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("Invoices", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        return None

    def create_invoice_from_delivery(self, delivery_doc_entry: int) -> Optional[Dict]:
        delivery = self.get_delivery_by_id(delivery_doc_entry)
        if not delivery:
            return None
        doc_lines = []
        for line in delivery.get("DocumentLines", []):
            doc_lines.append({
                "BaseType":     15,   # Delivery Note
                "BaseEntry":    delivery_doc_entry,
                "BaseLine":     line["LineNum"],
                "Quantity":     line["Quantity"],
                "WarehouseCode": line.get("WarehouseCode", ""),
            })
        payload = {
            "CardCode":   delivery["CardCode"],
            "DocDate":    delivery["DocDate"],
            "DocDueDate": delivery["DocDueDate"],
            "DocumentLines": doc_lines,
        }
        return self.create_invoice(payload)

    # ══════════════════════════════════════════════════════
    # Credit & Debit Memos
    # ══════════════════════════════════════════════════════

    def get_all_credit_memos(self, top: int = 100) -> List[Dict]:
        return self._fetch_all("CreditNotes", top=top)

    def get_credit_memo_by_id(self, doc_entry: int) -> Optional[Dict]:
        resp = self._get(f"CreditNotes({doc_entry})")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def create_credit_memo(self, payload: Dict) -> Optional[Dict]:
        resp = self._post("CreditNotes", payload)
        if resp and resp.status_code == 201:
            return resp.json()
        return None

    def create_credit_memo_from_invoice(self, invoice_doc_entry: int) -> Optional[Dict]:
        invoice = self.get_invoice_by_id(invoice_doc_entry)
        if not invoice:
            return None
        doc_lines = []
        for line in invoice.get("DocumentLines", []):
            doc_lines.append({
                "BaseType":     13,   # A/R Invoice
                "BaseEntry":    invoice_doc_entry,
                "BaseLine":     line["LineNum"],
                "Quantity":     line["Quantity"],
                "WarehouseCode": line.get("WarehouseCode", ""),
            })
        payload = {
            "CardCode":   invoice["CardCode"],
            "DocDate":    invoice["DocDate"],
            "DocumentLines": doc_lines,
        }
        return self.create_credit_memo(payload)

    def get_all_debit_memos(self, top: int = 100) -> List[Dict]:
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

    # ══════════════════════════════════════════════════════
    # Business Partners, Sales Persons, Items
    # ══════════════════════════════════════════════════════

    def get_business_partners(self, top: int = 2000, search: str = "") -> List[Dict]:
        # Only cache non-search calls (search results vary by query)
        cache_key = f"business_partners:{top}" if not search else None
        if cache_key:
            cached = _cache_get(cache_key)
            if cached is not None:
                logger.debug("get_business_partners → cache hit (%d records)", len(cached))
                return cached

        self.ensure_authenticated()
        salespersons = self.get_sales_persons() or {}
        sales_map    = {s["SalesEmployeeCode"]: s for s in salespersons.get("value", [])}
        marketgroup  = self.get_markets() or {}

        extra: Dict = {}
        if search:
            extra["$filter"] = f"contains(CardName,'{search}') or contains(CardCode,'{search}')"

        raw = self._fetch_all(
            "BusinessPartners",
            select="CardCode,CardName,Address,Phone1,FederalTaxID,CurrentAccountBalance,SalesPersonCode,GroupCode",
            extra_params=extra,
            top=top
        )
        for bp in raw:
            bp["salesEmployeeDetails"] = sales_map.get(bp.get("SalesPersonCode"), {})
            bp["MarketDetails"]        = marketgroup.get(bp.get("GroupCode"), {})

        if cache_key:
            _cache_set(cache_key, raw)
        return raw

    def get_markets(self, search: str = "") -> Optional[Dict]:
        self.ensure_authenticated()
        raw = self._fetch_all("BusinessPartnerGroups", top=200)
        if search:
            return [m for m in raw if search.lower() in (m.get("Name") or "").lower()]
        return {m["Code"]: m for m in raw}

    def get_sales_persons(self) -> Optional[Dict]:
        resp = self._get(
            "SalesPersons",
            params={"$select": "SalesEmployeeCode,SalesEmployeeName,Active,Email"}
        )
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def sales_employee_by_id(self, emp_id: int, select: str = "") -> Optional[Dict]:
        params: Dict = {"$filter": f"SalesEmployeeCode eq {emp_id}"}
        if select:
            params["$select"] = select
        resp = self._get("SalesPersons", params=params)
        if resp and resp.status_code == 200:
            return resp.json().get("value", [{}])
        return [{"SalesEmployeeCode": 0, "SalesEmployeeName": "No Sales Employee"}]

    def get_items(self, top: int = 10_000) -> List[Dict]:
        cache_key = f"items:{top}"
        cached = _cache_get(cache_key)
        if cached is not None:
            logger.debug("get_items → cache hit (%d records)", len(cached))
            return cached
        data = self._fetch_all(
            "Items",
            select="ItemCode,ItemName,ItemsGroupCode,SalesItem,InventoryItem",
            top=top
        )
        _cache_set(cache_key, data)
        return data

    def get_item_by_code(self, item_code: str) -> Optional[Dict]:
        resp = self._get(f"Items('{item_code}')")
        if resp and resp.status_code == 200:
            return resp.json()
        return None

    def get_warehouses(self) -> List[Dict]:
        return self._fetch_all("Warehouses", select="WarehouseCode,WarehouseName", top=100)

    def get_tax_codes(self) -> List[Dict]:
        return self._fetch_all("VatGroups", select="Code,Name", top=100)

    def get_metadata(self) -> Optional[str]:
        if not self.ensure_authenticated():
            return None
        try:
            url  = f"{self.base_url}/$metadata"
            resp = self.session.get(url, timeout=TIMEOUT)
            return resp.text if resp.status_code == 200 else None
        except Exception as e:
            logger.exception("get_metadata error: %s", e)
            return None

    # ══════════════════════════════════════════════════════
    # Deliveries — extra helpers
    # ══════════════════════════════════════════════════════

    def get_all_deliveries(self, top: int = 500) -> List[Dict]:
        return self.get_deliveries(top=top)

    def get_all_deliveries_by_market(self, search: str = "") -> List[Dict]:
        raw = self.get_deliveries(top=500)
        if search:
            raw = [d for d in raw if search.lower() in (d.get("CardName") or "").lower()]
        return raw

    # ── Cache management ──────────────────────────────────────────────────
    def invalidate_cache(self, prefix: str = ""):
        """
        Clear the in-process cache. Call this after any write that changes
        the orders/picklist data (create_sales_order, create_pick_list, etc.)
        so the next page load fetches fresh data from SAP.

        prefix examples:
          ""                     → clear everything
          "all_sales_orders"     → clear only the SO list cache
          "open_orders_no_pick"  → clear only the no-picklist cache
        """
        _cache_clear(prefix)
        logger.debug("Cache invalidated (prefix=%r)", prefix)


sap_client = SAPClient()