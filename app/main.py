
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette import status
from starlette.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import BaseAppException
from app.core.logging_config import setup_logging
from app.core.security import get_current_user_optional
from app.database import get_db
from app.routers import ui, auth, converter, admin, sap, user_management, ui_sap_routes
from app.routers.profile import profile_router

import logging
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
setup_logging()
logger = logging.getLogger(__name__)

show_docs = settings.API_DOCS

app = FastAPI(
    docs_url="/docs" if show_docs else None,
    redoc_url="/redoc" if show_docs else None,
    openapi_url="/openapi.json" if show_docs else None,
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="SAP B1 Warehouse Management",
    debug=settings.DEBUG,
)

# ── Middleware ────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static files ──────────────────────────────────────────
# FIX: was mounted TWICE — once to "static/", once to "src/"
# Only mount once, pointing to your actual static folder.
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Routers ───────────────────────────────────────────────
app.include_router(auth.auth_router, tags=["Authentication"])
app.include_router(ui.ui_router, tags=["UI"])
app.include_router(converter.converter_router, tags=["Converter"])
app.include_router(admin.admin_router, tags=["Admin"])
app.include_router(sap.sap_router, tags=["SAP"])
app.include_router(user_management.user_management_router, tags=["User Management"])
app.include_router(profile_router, tags=["Profile"])
app.include_router(ui_sap_routes.ui_sap_router, tags=["UI SAP"])


# ── Exception Handlers ────────────────────────────────────
@app.exception_handler(BaseAppException)
async def app_exception_handler(request: Request, exc: BaseAppException):
    accept = request.headers.get("accept", "")
    if "text/html" in accept or request.url.path.startswith(("/dashboard", "/converter", "/pick")):
        if exc.status_code in (401, 403):
            return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code in (401, 403):
        accept = request.headers.get("accept", "")
        if "text/html" in accept or request.url.path.startswith(("/dashboard", "/converter", "/pick")):
            return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


# ── Root ──────────────────────────────────────────────────
@app.get("/")
async def root(request: Request):
    try:
        db = next(get_db())
        current_user = await get_current_user_optional(request, None, db)
        if current_user:
            return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)
    except Exception:
        pass
    return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
