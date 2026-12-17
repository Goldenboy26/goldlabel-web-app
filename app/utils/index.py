from typing import Callable, Awaitable, Optional, Tuple, List
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Response, Query
from fastapi.responses import JSONResponse, Response
from app.type import PlatformFunction
import os
from datetime import date

def human_readable_size(size_bytes: int) -> str:
    if size_bytes == 0:
        return "0B"
    
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    i = 0
    size = float(size_bytes)

    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    
    return f"{size:.2f} {units[i]}"

# util func
async def response(files: List[UploadFile] = File(...), response_type: str = Query("xml", description="Response type: json or xml"), platform: PlatformFunction = None):
    meta = None
    results = []
    output = None
    pc_name = os.environ.get("COMPUTERNAME")
    curr_date = date.today()

    for file in files:
        if file.filename.endswith(".zip"):
            output = await process_response_status(results, platform, file, response_type)
        else:
            file.file.seek(0)
            output = await process_response_status(results, platform, file, response_type)

        meta = {
            "uploaded": {"by": pc_name, "at": curr_date.isoformat()},
            "filename": file.filename,
            "content_type": file.content_type,
            "size": human_readable_size(len(await file.read()))
        }

        if response_type.lower().strip() == 'json':
            return JSONResponse(content={"meta": meta, "output" : results})
        else: return Response(content=output, media_type="application/xml")
    return None


async def process_response_status(results: list, platform: PlatformFunction,  file: UploadFile, response_type: str):
    status, message, xml_content = await platform(file)
    if xml_content:
        # success
        output = xml_content.decode() if response_type.lower().strip() == 'json' else xml_content
        results.append({"filename": file.filename, "status": status, "message": message, "output": output})
        return output
    else:
        # error
        results.append({"filename": file.filename, "status": status, "message": message})
        return None
