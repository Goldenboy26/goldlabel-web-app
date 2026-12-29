import io
import zipfile
from typing import List, Optional

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, FastAPI, Query, Request
from fastapi.responses import Response
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.upload_audit import (
    get_client_hostname,
    start_upload_log,
    finish_upload_log,
)

from app.utils.index import response
from app.database import get_db
from app.models.models import SupermarketMapping
from converter.converter import xml_file, alfamart_xml, super8_xml, ultramega_xml, puregold_v4_xml, puregold_v1_xml, \
    ever_xml, shopee_to_xml, lazada_to_xml, tiktok_excel_to_xml, suy_sing_to_xml, sm_v2_xml, waltermart_xml, \
    alfamart_v2_xml, sm_grn, sm_v1_xml, waltermart_adre_xml, sm_v1_sap_xml, sm_v1_sap_multi_site_consolidation_xml, \
    sm_v2_backtrack_xml

app = FastAPI()
converter_router = APIRouter()
templates = Jinja2Templates(directory="src")


def audited_converter(request: Request, platform: str, converter):
    """Wrap a converter so each uploaded file gets its own audit record."""
    async def execute(file: UploadFile):
        client_ip = request.client.host if request.client else None
        hostname = await run_in_threadpool(get_client_hostname, client_ip)

        log_id = await run_in_threadpool(
            start_upload_log,
            hostname=hostname,
            client_ip=client_ip,
            filename=file.filename,
            converter=platform.upper(),
            file_size=getattr(file, "size", None),
        )

        try:
            status, message, content = await converter(file)
        except Exception as exc:
            await run_in_threadpool(
                finish_upload_log,
                log_id,
                status="ERROR",
                message=str(exc),
            )
            raise

        final_status = "SUCCESS" if status == "Success" else "FAILED"
        await run_in_threadpool(
            finish_upload_log,
            log_id,
            status=final_status,
            message=message,
        )

        return status, message, content

    return execute

@converter_router.get("/docs", include_in_schema=False)
async def swagger_ui():
    html = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="-"
    )

    html_str = html.body.decode("utf-8")
    html_str = html_str.replace(
        "</head>",
        "<script>document.title='Converter';</script></head>"
    )

    return HTMLResponse(content=html_str)


# Health check
@converter_router.get("/health")
def check():
    return {"message": "OK"}


@converter_router.post("/upload", include_in_schema=False)
async def upload_file(
        request: Request,
        platform: str = Form(...),
        files: List[UploadFile] = File(...)
):
    try:
        converted_results = []

        for file in files:
            if not file.filename.endswith(('.xlsx', '.xls', '.csv', '.xml', '.zip')):
                continue

            if platform == "tiktok":
                status, message, content = await audited_converter(request, platform, tiktok_excel_to_xml)(file)
            elif platform == "lazada":
                status, message, content = await audited_converter(request, platform, lazada_to_xml)(file)
            elif platform == "shopee":
                status, message, content = await audited_converter(request, platform, shopee_to_xml)(file)
            elif platform == "super_8":
                status, message, content = await audited_converter(request, platform, super8_xml)(file)
            elif platform == "puregold_v1":
                status, message, content = await audited_converter(request, platform, puregold_v1_xml)(file)
            elif platform == "puregold_v4":
                status, message, content = await audited_converter(request, platform, puregold_v4_xml)(file)
            elif platform == "suy_sing":
                status, message, content = await audited_converter(request, platform, suy_sing_to_xml)(file)
            elif platform == "ever":
                status, message, content = await audited_converter(request, platform, ever_xml)(file)
            elif platform == "ultramega":
                status, message, content = await audited_converter(request, platform, ultramega_xml)(file)
            elif platform == "alfamart":
                status, message, content = await audited_converter(request, platform, alfamart_xml)(file)
            elif platform == "alfamart_v2":
                status, message, content = await audited_converter(request, platform, alfamart_v2_xml)(file)
            elif platform == "sm_v1":
                status, message, content = await audited_converter(request, platform, sm_v1_xml)(file)
            elif platform == "sm_v2":
                status, message, content = await audited_converter(request, platform, sm_v2_xml)(file)
            elif platform == "sm_v2_backtrack":
                status, message, content = await audited_converter(request, platform, sm_v2_backtrack_xml)(file)
            elif platform == "sm_v1_sap_xml":
                status, message, content = await audited_converter(request, platform, sm_v1_sap_xml)(file)
            elif platform == "sm_v1_sap_multi_site_consolidation_xml":
                status, message, content = await audited_converter(request, platform, sm_v1_sap_multi_site_consolidation_xml)(file)
            elif platform == "waltermart":
                status, message, content = await audited_converter(request, platform, waltermart_xml)(file)
            elif platform == "other_xml":
                status, message, content = await audited_converter(request, platform, xml_file)(file)
            elif platform == 'sm_grn':
                status, message, content = await audited_converter(request, platform, sm_grn)(file)
            elif platform == 'waltermart_adre':
                status, message, content = await audited_converter(request, platform, waltermart_adre_xml)(file)
            else:
                raise HTTPException(status_code=400, detail="Platform not supported.")

            if status == "Success":
                converted_results.append({
                    "filename": f"{file.filename}_converted.xml",
                    "content": content
                })
            else:
                print(f"Error converting {file.filename}: {message}")

        if not converted_results:
            raise HTTPException(status_code=400, detail="No files were successfully converted.")

        if len(converted_results) == 1:
            res = converted_results[0]
            # print(res)
            return Response(
                content=res["content"],
                media_type="application/xml",
                headers={"Content-Disposition": f"attachment; filename={res['filename'].replace(',', '_').replace('@', '_')}"}
            )

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            for res in converted_results:
                zip_file.writestr(res["filename"], res["content"])

        return Response(
            content=content,
            media_type="application/xml",
            headers={
                "Content-Disposition": f"attachment; filename={platform}_converted.xml"
            }
        )

    except Exception as e:
        print(f"{e}")
        raise HTTPException(status_code=500, detail=str(e))


@converter_router.get("/supermarket")
def get_supermarket(market: Optional[str] = Query(''), db: Session = Depends(get_db)):
    try:
        supermarket_mapping = tuple()

        if not market:
            supermarket_mapping = (
                db.query(SupermarketMapping)
                .all()
            )
        else:
            supermarket_mapping = (
                db.query(SupermarketMapping)
                .filter(SupermarketMapping.market == market.upper())
                .all()
            )

        return supermarket_mapping

    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is unreachable")


# ok
@converter_router.post("/converter/sm")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "SM", xml_file)
    )

# ok
@converter_router.post("/converter/wm")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("json", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "WALTERMART", waltermart_xml)
    )

@converter_router.post("/converter/wm_xmas")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("json", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "WALTERMART_XMAS", waltermart_xml)
    )

# ok
@converter_router.post("/converter/sm_v2")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "SM_V2", sm_v2_xml)
    )


# ok
@converter_router.post("/converter/ultramega")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "ULTRAMEGA", ultramega_xml)
    )


# ok
@converter_router.post("/converter/tiktok")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "TIKTOK", tiktok_excel_to_xml)
    )


# ok
@converter_router.post("/converter/lazada")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "LAZADA", lazada_to_xml)
    )


# ok
@converter_router.post("/converter/shopee")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "SHOPEE", shopee_to_xml)
    )


# ok
@converter_router.post("/converter/ever")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "EVER", ever_xml)
    )


# ok
@converter_router.post("/converter/puregold_v1")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "PUREGOLD_V1", puregold_v1_xml)
    )


# ok
@converter_router.post("/converter/puregold_v4")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "PUREGOLD_V4", puregold_v4_xml)
    )


# ok
@converter_router.post("/converter/super8")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "SUPER8", super8_xml)
    )


# ok
@converter_router.post("/converter/alfamart")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "ALFAMART", alfamart_xml)
    )

# ok
@converter_router.post("/converter/alfamart_v2")
async def upload_file(request: Request, files: List[UploadFile] = File(...),
                      response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "ALFAMART_V2", alfamart_v2_xml)
    )


# ok
@converter_router.post("/converter/suy_sing")
async def upload_zip(request: Request, files: List[UploadFile] = File(...),
                     response_type: str = Query("xml", description="Response type: json or xml")):
    return await response(
        files,
        response_type,
        audited_converter(request, "SUY_SING", suy_sing_to_xml)
    )
