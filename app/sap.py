"""
SAP B1 Integration Router
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import models, crud
from app.core.constants import UserRole
from app.core.security import get_current_user
from app.database import get_db
from app.utils.sap_client import SAPClient

sap_router = APIRouter()
templates = Jinja2Templates(directory="src")
deliveries = SAPClient()

@sap_router.get("/sap", response_class=HTMLResponse)
async def sap_page(
    request: Request,
    # current_user: models.User = Depends(get_current_user),
    # db: Session = Depends(get_db)
):
    # Check page access
    # from app.core.security import require_page_access
    # page_checker = require_page_access("/sap")
    # page_checker(current_user, db)
    #
    # # Get user's accessible pages
    # if current_user.role == UserRole.ADMIN.value:
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)
    
    return templates.TemplateResponse(
        "authenticated_pages/sap.html",
        {
            "request": request,
            # "user": current_user,
            # "accessible_pages": accessible_pages
        }
    )

@sap_router.get("/api/sap/test-connection", response_class=JSONResponse)
async def test_sap_connection(
    # current_user: models.User = Depends(get_current_user),
    # db: Session = Depends(get_db)
):
    """Test SAP Service Layer connection."""
    try:

        # Check if user has access to SAP page
        # if not crud.user_has_page_access(db, current_user.id, "/sap"):
        #     if current_user.role != UserRole.ADMIN.value:
        #         raise HTTPException(status_code=403, detail="Access denied")

        client = SAPClient()
        result = client.test_connection()
        return result
    except Exception as e:
        print(e)


@sap_router.get("/api/sap/orders", response_class=JSONResponse)
async def get_sap_orders(
    top: int = 10,
    skip: int = 0,
    # current_user: models.User = Depends(get_current_user),
    # db: Session = Depends(get_db)
):
    """Get orders from SAP."""
    # Check if user has access to SAP page
    # if not crud.user_has_page_access(db, current_user.id, "/sap"):
    #     if current_user.role != UserRole.ADMIN.value:
    #         raise HTTPException(status_code=403, detail="Access denied")
    
    client = SAPClient()
    try:
        result = client.get_orders(top=top, skip=skip)
        print(result)
        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to retrieve orders"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@sap_router.get("/api/sap/business-partners", response_class=JSONResponse)
async def get_sap_business_partners(
    top: int = 10,
    skip: int = 0,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get business partners from SAP."""
    # Check if user has access to SAP page
    if not crud.user_has_page_access(db, current_user.id, "/sap"):
        if current_user.role != UserRole.ADMIN.value:
            raise HTTPException(status_code=403, detail="Access denied")
    
    client = SAPClient()
    try:
        result = client.get_business_partners(top=top, skip=skip)
        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to retrieve business partners"}
    except Exception as e:
        return {"success": False, "message": str(e)}
    finally:
        client.logout()


@sap_router.get("/api/sap/items", response_class=JSONResponse)
async def get_sap_items(
    top: int = 10,
    skip: int = 0,
    # current_user: models.User = Depends(get_current_user),
    # db: Session = Depends(get_db)
):
    """Get items/products from SAP."""
    # Check if user has access to SAP page
    # if not crud.user_has_page_access(db, current_user.id, "/sap"):
    #     if current_user.role != UserRole.ADMIN.value:
    #         raise HTTPException(status_code=403, detail="Access denied")
    
    client = SAPClient()
    try:
        result = client.get_items(top=top, skip=skip)
        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to retrieve items"}
    except Exception as e:
        return {"success": False, "message": str(e)}
    finally:
        client.logout()


@sap_router.post("/api/sap/sql-view", response_class=JSONResponse)
async def execute_sql_view(
    request: Request,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Execute a SQL View in SAP."""
    # Check if user has access to SAP page
    if not crud.user_has_page_access(db, current_user.id, "/sap"):
        if current_user.role != UserRole.ADMIN.value:
            raise HTTPException(status_code=403, detail="Access denied")
    
    data = await request.json()
    view_name = data.get("view_name")
    
    if not view_name:
        raise HTTPException(status_code=400, detail="view_name is required")
    
    client = SAPClient()
    try:
        result = client.execute_sql_view(view_name)
        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to execute SQL view"}
    except Exception as e:
        return {"success": False, "message": str(e)}
    finally:
        client.logout()


@sap_router.get("/api/sap/deliveries", response_class=JSONResponse)
async def get_deliveries(
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Get business partners from SAP."""
    # Check if user has access to SAP page
    # if not crud.user_has_page_access(db, current_user.id, "/sap"):
    #     if current_user.role != UserRole.ADMIN.value:
    #         raise HTTPException(status_code=403, detail="Access denied")

    try:
        result = deliveries.get_all_deliveries()
        print(result)

        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to retrieve deliveries"}
    except Exception as e:
        return {"success": False, "message": str(e)}


@sap_router.get("/api/sap/deliveries/{id}", response_class=JSONResponse)
async def get_deliveries(
        id: int = 0,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Get business partners from SAP."""
    # Check if user has access to SAP page
    # if not crud.user_has_page_access(db, current_user.id, "/sap"):
    #     if current_user.role != UserRole.ADMIN.value:
    #         raise HTTPException(status_code=403, detail="Access denied")

    try:
        result = deliveries.get_delivery_by_id(id)
        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to retrieve deliveries"}
    except Exception as e:
        return {"success": False, "message": str(e)}


@sap_router.get('/api/sap/sample/deliveries', response_class=JSONResponse)
async def get_deliveries(
        id: int = 0,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Get business partners from SAP."""
    # Check if user has access to SAP page
    # if not crud.user_has_page_access(db, current_user.id, "/sap"):
    #     if current_user.role != UserRole.ADMIN.value:
    #         raise HTTPException(status_code=403, detail="Access denied")

    try:
        result = deliveries.get_deliveries()
        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to retrieve deliveries"}
    except Exception as e:
        return {"success": False, "message": str(e)}


@sap_router.get('/api/sap/sample/sales_orders', response_class=JSONResponse)
async def get_sales_orders(
        id: int = 0,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Get business partners from SAP."""
    # Check if user has access to SAP page
    # if not crud.user_has_page_access(db, current_user.id, "/sap"):
    #     if current_user.role != UserRole.ADMIN.value:
    #         raise HTTPException(status_code=403, detail="Access denied")

    try:
        result = deliveries.get_sales_orders()
        if result:
            return {"success": True, "data": result}
        else:
            return {"success": False, "message": "Failed to retrieve deliveries"}
    except Exception as e:
        return {"success": False, "message": str(e)}
