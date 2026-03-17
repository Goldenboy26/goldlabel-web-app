# """
# Real-Time Updates via Server-Sent Events (SSE)
# ───────────────────────────────────────────────
# How it works:
#   1. Browser opens a persistent HTTP connection to /stream/sales-orders
#   2. FastAPI polls SAP B1 every N seconds in a background task
#   3. When a new document is detected, the server pushes the data to ALL
#      connected browsers instantly — no page refresh needed.
#
# Install:  pip install sse-starlette --break-system-packages
#
# Wire up in main.py:
#     from app.utils.realtime import realtime_router, start_polling
#     from contextlib import asynccontextmanager
#
#     @asynccontextmanager
#     async def lifespan(app: FastAPI):
#         await start_polling()        # start background polling on startup
#         yield
#
#     app = FastAPI(lifespan=lifespan)
#     app.include_router(realtime_router)
# """
# import asyncio
# import json
# import logging
# from datetime import datetime
# from typing import Dict, List, Set, AsyncGenerator
#
# from fastapi import APIRouter
# from sse_starlette.sse import EventSourceResponse
#
# from app.utils.sap_client import sap_client
#
# logger = logging.getLogger(__name__)
# realtime_router = APIRouter(prefix="/stream")
#
# # ──────────────────────────────────────────────
# # Event Bus — broadcast to all connected clients
# # ──────────────────────────────────────────────
#
# class EventBus:
#     def __init__(self):
#         self._queues: Set[asyncio.Queue] = set()
#
#     def subscribe(self) -> asyncio.Queue:
#         q: asyncio.Queue = asyncio.Queue(maxsize=50)
#         self._queues.add(q)
#         logger.debug("SSE client connected. Total: %d", len(self._queues))
#         return q
#
#     def unsubscribe(self, q: asyncio.Queue):
#         self._queues.discard(q)
#         logger.debug("SSE client disconnected. Total: %d", len(self._queues))
#
#     async def broadcast(self, event: str, data: dict):
#         dead = set()
#         for q in self._queues:
#             try:
#                 await q.put({"event": event, "data": data})
#             except asyncio.QueueFull:
#                 dead.add(q)
#         for q in dead:
#             self._queues.discard(q)
#
#
# bus = EventBus()
#
#
# # ──────────────────────────────────────────────
# # State tracker — remember last seen DocEntry
# # per document type so we only push NEW records
# # ──────────────────────────────────────────────
#
# class PollingState:
#     def __init__(self):
#         self.last_so_entry: int = 0
#         self.last_dn_entry: int = 0
#         self.last_inv_entry: int = 0
#         self.initialized: bool = False
#
#
# state = PollingState()
#
# POLL_INTERVAL_SECONDS = 10   # How often to check SAP for new documents
#
#
# # ──────────────────────────────────────────────
# # Background polling task
# # ──────────────────────────────────────────────
#
# async def _poll_sales_orders():
#     """Fetch latest Sales Order and broadcast if new."""
#     try:
#         loop = asyncio.get_event_loop()
#         latest = await loop.run_in_executor(
#             None, sap_client.get_last_sales_order
#         )
#         if not latest:
#             return
#
#         doc_entry = latest.get("DocEntry", 0)
#
#         if not state.initialized:
#             # On first run, just record the current max — don't broadcast
#             state.last_so_entry = doc_entry
#             return
#
#         if doc_entry > state.last_so_entry:
#             state.last_so_entry = doc_entry
#             await bus.broadcast("new_sales_order", {
#                 "DocEntry": latest.get("DocEntry"),
#                 "DocNum": latest.get("DocNum"),
#                 "CardCode": latest.get("CardCode"),
#                 "CardName": latest.get("CardName"),
#                 "DocDate": latest.get("DocDate", "")[:10],
#                 "DocTotal": latest.get("DocTotal"),
#                 "DocStatus": latest.get("DocStatus"),
#                 "timestamp": datetime.now().isoformat(),
#             })
#             logger.info("New Sales Order detected: SO#%s", latest.get("DocNum"))
#
#     except Exception as e:
#         logger.exception("Error polling sales orders: %s", e)
#
#
# async def _poll_deliveries():
#     """Fetch latest Delivery Note and broadcast if new."""
#     try:
#         loop = asyncio.get_event_loop()
#         latest = await loop.run_in_executor(
#             None,
#             lambda: sap_client.get_adjacent_delivery(999999999, "prev")  # gets last
#         )
#         if not latest:
#             return
#
#         doc_entry = latest.get("DocEntry", 0)
#
#         if not state.initialized:
#             state.last_dn_entry = doc_entry
#             return
#
#         if doc_entry > state.last_dn_entry:
#             state.last_dn_entry = doc_entry
#             await bus.broadcast("new_delivery", {
#                 "DocEntry": latest.get("DocEntry"),
#                 "DocNum": latest.get("DocNum"),
#                 "CardCode": latest.get("CardCode"),
#                 "CardName": latest.get("CardName"),
#                 "DocDate": latest.get("DocDate", "")[:10],
#                 "DocTotal": latest.get("DocTotal"),
#                 "timestamp": datetime.now().isoformat(),
#             })
#             logger.info("New Delivery Note detected: DN#%s", latest.get("DocNum"))
#
#     except Exception as e:
#         logger.exception("Error polling deliveries: %s", e)
#
#
# async def _poll_invoices():
#     """Fetch latest A/R Invoice and broadcast if new."""
#     try:
#         loop = asyncio.get_event_loop()
#
#         # Use run_in_executor so blocking SAP call doesn't freeze the event loop
#         def _get_latest_invoice():
#             resp = sap_client._get("Invoices", params={
#                 "$orderby": "DocEntry desc",
#                 "$top": 1,
#                 "$select": "DocEntry,DocNum,CardCode,CardName,DocDate,DocTotal,DocStatus"
#             })
#             if resp and resp.status_code == 200:
#                 val = resp.json().get("value", [])
#                 return val[0] if val else None
#             return None
#
#         latest = await loop.run_in_executor(None, _get_latest_invoice)
#         if not latest:
#             return
#
#         doc_entry = latest.get("DocEntry", 0)
#
#         if not state.initialized:
#             state.last_inv_entry = doc_entry
#             return
#
#         if doc_entry > state.last_inv_entry:
#             state.last_inv_entry = doc_entry
#             await bus.broadcast("new_invoice", {
#                 "DocEntry": latest.get("DocEntry"),
#                 "DocNum": latest.get("DocNum"),
#                 "CardCode": latest.get("CardCode"),
#                 "CardName": latest.get("CardName"),
#                 "DocDate": latest.get("DocDate", "")[:10],
#                 "DocTotal": latest.get("DocTotal"),
#                 "timestamp": datetime.now().isoformat(),
#             })
#             logger.info("New Invoice detected: INV#%s", latest.get("DocNum"))
#
#     except Exception as e:
#         logger.exception("Error polling invoices: %s", e)
#
#
# async def _polling_loop():
#     """Main background loop — runs forever."""
#     logger.info("SAP real-time polling started (every %ds)", POLL_INTERVAL_SECONDS)
#
#     # First run: seed state without broadcasting
#     await _poll_sales_orders()
#     await _poll_deliveries()
#     await _poll_invoices()
#     state.initialized = True
#     logger.info("Polling state initialized. Watching for new documents...")
#
#     while True:
#         await asyncio.sleep(POLL_INTERVAL_SECONDS)
#         await _poll_sales_orders()
#         await _poll_deliveries()
#         await _poll_invoices()
#
#
# async def start_polling():
#     """Call this from your FastAPI lifespan startup."""
#     asyncio.create_task(_polling_loop())
#
#
# # ──────────────────────────────────────────────
# # SSE Endpoints — browsers connect here
# # ──────────────────────────────────────────────
#
# async def _event_generator(queue: asyncio.Queue) -> AsyncGenerator:
#     """Yield SSE events from the queue until client disconnects."""
#     try:
#         # Send a heartbeat immediately so the browser knows it's connected
#         yield {"event": "connected", "data": json.dumps({"status": "connected", "poll_interval": POLL_INTERVAL_SECONDS})}
#
#         while True:
#             try:
#                 # Wait for next event with a heartbeat timeout
#                 msg = await asyncio.wait_for(queue.get(), timeout=30)
#                 yield {
#                     "event": msg["event"],
#                     "data": json.dumps(msg["data"])
#                 }
#             except asyncio.TimeoutError:
#                 # Send heartbeat to keep connection alive
#                 yield {"event": "heartbeat", "data": json.dumps({"ts": datetime.now().isoformat()})}
#
#     except asyncio.CancelledError:
#         pass
#     finally:
#         bus.unsubscribe(queue)
#
#
# @realtime_router.get("/sales-orders")
# async def stream_sales_orders():
#     """
#     SSE stream for all document types.
#     Browser connects once, receives push notifications forever.
#     """
#     queue = bus.subscribe()
#     return EventSourceResponse(_event_generator(queue))
#
#
# @realtime_router.get("/ping")
# async def ping():
#     """Force-broadcast a test event (for development/testing)."""
#     await bus.broadcast("test", {"message": "ping from server", "ts": datetime.now().isoformat()})
#     return {"ok": True, "clients": len(bus._queues)}
