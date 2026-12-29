from fastapi import FastAPI
from fastapi.security import HTTPBasic
from fastapi.staticfiles import StaticFiles

from app.routers import ui, auth, supermarket, supermarket_rows
from app.routers import converter

app = FastAPI(
    docs_url=None,
    title="Converter",
    version="1.0.0",
    description="Convert Suy Sing XML to SAP B1 format"
)

security = HTTPBasic()

# app.include_router(auth.auth_router)
app.include_router(ui.ui_router)
app.include_router(converter.converter_router)
app.include_router(supermarket.supermarket)
app.include_router(supermarket_rows.supermarket_rows)
app.mount("/static", StaticFiles(directory="src"), name="static")