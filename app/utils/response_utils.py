"""
Response utility functions for file conversion endpoints.
"""
import os
from datetime import date
from typing import List, Optional

from fastapi import UploadFile, File, Query, Response, HTTPException
from fastapi.responses import JSONResponse

from app.core.exceptions import ConversionError
from app.core.types import PlatformFunction


def human_readable_size(size_bytes: int) -> str:
    """Convert bytes to human-readable format."""
    if size_bytes == 0:
        return "0B"
    
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    i = 0
    size = float(size_bytes)
    
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    
    return f"{size:.2f} {units[i]}"


async def process_response_status(
    results: list,
    platform: PlatformFunction,
    file: UploadFile,
    response_type: str
) -> Optional[bytes]:
    """Process conversion response and update results list."""
    try:
        status, message, xml_content = await platform(file)
        if xml_content:
            # Success
            output = xml_content.decode() if response_type.lower().strip() == 'json' else xml_content
            results.append({
                "filename": file.filename,
                "status": status,
                "message": message,
                "output": output
            })
            return xml_content
        else:
            # Error
            results.append({
                "filename": file.filename,
                "status": status,
                "message": message
            })
            return None
    except Exception as e:
        raise ConversionError(
            message=f"Conversion failed: {str(e)}",
            filename=file.filename
        )


async def create_conversion_response(
    files: List[UploadFile] = File(...),
    response_type: str = Query("xml", description="Response type: json or xml"),
    platform: PlatformFunction = None
) -> Response:
    """Create standardized response for file conversion endpoints."""
    if platform is None:
        raise HTTPException(status_code=400, detail="Platform function not provided")
    
    meta = None
    results = []
    output = None
    pc_name = os.environ.get("COMPUTERNAME", "unknown")
    curr_date = date.today()

    for file in files:
        if file.filename.endswith(".zip"):
            output = await process_response_status(results, platform, file, response_type)
        else:
            file.file.seek(0)
            output = await process_response_status(results, platform, file, response_type)

        # Get file size
        file.file.seek(0)
        file_content = await file.read()
        file_size = len(file_content)

        meta = {
            "uploaded": {
                "by": pc_name,
                "at": curr_date.isoformat()
            },
            "filename": file.filename,
            "content_type": file.content_type,
            "size": human_readable_size(file_size)
        }

    if response_type.lower().strip() == 'json':
        return JSONResponse(content={"meta": meta, "output": results})
    else:
        return Response(content=output, media_type="application/xml")

