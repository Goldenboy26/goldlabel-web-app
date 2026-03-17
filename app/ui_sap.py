from datetime import datetime
import random

from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import models, crud
from app.core.security import get_current_user
from app.database import get_db
from app.schemas.user import UserResponse
from app.utils.sap_client import SAPClient
from app.utils import date_format, currency_format

ui_sap_router = APIRouter()
templates = Jinja2Templates(directory="src")

templates.env.filters["date_format"] = date_format.format_date
templates.env.filters["currency"] = currency_format.currency_format

client = SAPClient()


#Orders
@ui_sap_router.get("/orders/{id}", name='delivery')
async def get_all_orders(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()


    orders = client.get_sales_order_by_id(id)

    return templates.TemplateResponse(
        "sales_order.html",
        {
            "request": request,
            "sales_order": orders,
        }
    )

@ui_sap_router.get("/orders", name='orders')
async def get_all_sales_orders(
        request: Request,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()

    all_sales_orders = client.get_all_sales_orders()
    return templates.TemplateResponse(
        "sales_orders.html",
        {
            "request": request,
            "all_sales_orders": all_sales_orders,
        }
    )


@ui_sap_router.get("/orders/next/{id}", name='orders')
async def get_all_sales_orders(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()

    sales_orders = client.get_sales_order_by_id(id,True)

    return templates.TemplateResponse(
        "sales_order.html",
        {
            "request": request,
            "sales_order": sales_orders,
        }
    )



@ui_sap_router.get("/orders/prev/{id}", name='orders')
async def get_all_sales_orders(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()

    sales_orders = client.get_sales_order_by_id(id, decrement=True)

    return templates.TemplateResponse(
        "sales_order.html",
        {
            "request": request,
            "sales_order": sales_orders,
        }
    )


@ui_sap_router.get("/orders/last/{id}", name='orders')
async def get_all_sales_orders(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()
    sales_orders = client.get_sales_order_by_id(id, last=True)

    return templates.TemplateResponse(
        "sales_order.html",
        {
            "request": request,
            "sales_order": sales_orders,
        }
    )


@ui_sap_router.get("/orders/first/{id}", name='orders')
async def get_all_sales_orders(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()
    sales_orders = client.get_sales_order_by_id(id, first=True)

    return templates.TemplateResponse(
        "sales_order.html",
        {
            "request": request,
            "sales_order": sales_orders,
        }
    )


# Deliveries
@ui_sap_router.get("/delivery/{id}", name='delivery')
async def get_all_deliveries(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()


    delivery = client.get_delivery_by_id(id)

    return templates.TemplateResponse(
        "delivery.html",
        {
            "request": request,
            "delivery": delivery,
        }
    )

@ui_sap_router.get("/deliveries", name='deliveries')
async def get_all_deliveries(
        request: Request,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()

    all_deliveries = client.get_all_deliveries()
    return templates.TemplateResponse(
        "deliveries.html",
        {
            "request": request,
            "all_deliveries": all_deliveries,
        }
    )

@ui_sap_router.get("/delivery/{id}", name='delivery')
async def get_all_deliveries(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()


    delivery = client.get_delivery_by_id(id)

    return templates.TemplateResponse(
        "delivery.html",
        {
            "request": request,
            "delivery": delivery,
        }
    )



@ui_sap_router.get("/deliveries/next/{id}", name='orders')
async def get_all_sales_orders(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()

    sales_orders = client.get_sales_order_by_id(id,True)
    last_max_orders = client.get_last_max_orders()

    return templates.TemplateResponse(
        "sales_order.html",
        {
            "request": request,
            "sales_order": sales_orders,
            "max": last_max_orders
        }
    )



@ui_sap_router.get("/deliveries/prev/{id}", name='orders')
async def get_all_sales_orders(
        request: Request,
        id: int = 1,
        # current_user: models.User = Depends(get_current_user),
        # db: Session = Depends(get_db)
):
    """Converter page - requires page access permission"""
    # from app.core.security import require_page_access
    # # Check page access
    # page_checker = require_page_access("/converter")
    # page_checker(current_user, db)

    # # Get user's accessible pages
    # if current_user.has_role("admin"):
    #     accessible_pages = crud.get_pages(db, is_active=True)
    # else:
    #     accessible_pages = crud.get_user_pages(db, current_user.id)

    # user_safe = UserResponse.from_orm(current_user).dict()

    sales_orders = client.get_sales_order_by_id(id, decrement=True)

    return templates.TemplateResponse(
        "sales_order.html",
        {
            "request": request,
            "sales_order": sales_orders,
        }
    )

