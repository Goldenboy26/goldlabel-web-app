from os import getenv

from fastapi import FastAPI, Request, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette import status

from app.core.config import settings
from app.core.exceptions import BaseAppException
from app.core.logging_config import setup_logging
from app.core.security import get_current_user_optional
from app.database import get_db
from app.routers import ui, auth, converter, admin, sap, user_management, realtime, ui_sap_routes
from app.routers.profile import profile_router

# Setup logging
setup_logging()
# Log cookie settings for developer awareness
from app.core.config import settings as _settings
import logging
logger = logging.getLogger(__name__)

show_docs = settings.API_DOCS
app = FastAPI(
    docs_url="/docs" if show_docs else None,
    redoc_url="/redoc" if show_docs else None,
    openapi_url="/openapi.json" if show_docs else None,
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Convert Suy Sing XML to SAP B1 format",
    debug=settings.DEBUG
)

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# CORS middleware
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=settings.CORS_ORIGINS,
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# Include routers

@app.middleware("http")
async def what_database_your_in(request: Request, call_next):
    db_name = getenv("SAP_COMPANYDB")
    response = await call_next(request)
    response.headers["X-Database"] = str(db_name)

    return response

app.include_router(auth.auth_router, tags=["Authentication"])
app.include_router(ui.ui_router, tags=["UI"])
app.include_router(converter.converter_router, tags=["Converter"])
app.include_router(admin.admin_router, tags=["Admin"])
app.include_router(sap.sap_router, tags=["SAP"])
app.include_router(user_management.user_management_router, tags=["User Management"])
app.include_router(profile_router, tags=["Profile"])
# app.include_router(realtime.realtime_router, tags=["Real-time"])
app.include_router(ui_sap_routes.ui_sap_router, tags=["UI SAP"])

# Static files
app.mount("/static", StaticFiles(directory="src"), name="static")
#
# @app.exception_handler(BaseAppException)
# async def app_exception_handler(request: Request, exc: BaseAppException):
#     """Handle application-specific exceptions."""
#     accept = request.headers.get("accept", "")
#     if "text/html" in accept or request.url.path.startswith(("/dashboard", "/converter")):
#         if exc.status_code in (401, 403):
#             return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
#     return JSONResponse(
#         status_code=exc.status_code,
#         content={"detail": exc.detail}
#     )
#
#
# @app.exception_handler(HTTPException)
# async def http_exception_handler(request: Request, exc: HTTPException):
#     """Handle HTTP exceptions - redirect to login for 401/403 on HTML requests."""
#     if exc.status_code in (401, 403):
#         # Check if this is an HTML request
#         accept = request.headers.get("accept", "")
#         if "text/html" in accept or request.url.path.startswith(("/dashboard", "/converter")):
#             return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
#         # For API requests, return JSON
#         return JSONResponse(
#             status_code=exc.status_code,
#             content={"detail": exc.detail}
#         )
#     return JSONResponse(
#         status_code=exc.status_code,
#         content={"detail": exc.detail}
#     )


# @app.get("/")
# async def root(request: Request):
#     """Root route - redirects to login or dashboard based on authentication"""
#     try:
#         db = next(get_db())
#         current_user = await get_current_user_optional(request, None, db)
#         if not current_user:
#             return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)
#     except:
#         pass
#     return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)