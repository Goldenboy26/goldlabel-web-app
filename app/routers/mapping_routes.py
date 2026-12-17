import json
from typing import Optional

import xml.etree.ElementTree as ET
from io import BytesIO

from fastapi import APIRouter, HTTPException, Depends, Query, UploadFile, File
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.mapping_models import (
    MappingProfile,
    MappingField,
    MappingProfileCreate,
    MappingProfileResponse,
    MappingProfileWithFields,
    MappingFieldCreate,
    MappingFieldResponse,
)
from app.routers.mapping_engine import FieldResolver, load_active_profile, MissingRequiredFieldError

mapping = APIRouter(prefix="/api/mapping", tags=["Mapping Profiles"])


# ============================================================
# MappingProfile CRUD
# ============================================================

@mapping.get("/profiles")
def list_profiles(platform: Optional[str] = Query(''), db: Session = Depends(get_db)):
    try:
        q = db.query(MappingProfile).options(joinedload(MappingProfile.fields))
        if platform:
            q = q.filter(MappingProfile.platform == platform.upper())
        profiles = q.order_by(MappingProfile.platform, MappingProfile.version_label).all()
        return profiles
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is not reachable")


@mapping.get("/profiles/{profile_id}", response_model=MappingProfileWithFields)
def get_profile(profile_id: str, db: Session = Depends(get_db)):
    profile = (
        db.query(MappingProfile)
        .options(joinedload(MappingProfile.fields))
        .filter(MappingProfile.id == profile_id)
        .one_or_none()
    )
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@mapping.post("/profiles", response_model=MappingProfileResponse, status_code=201)
def create_profile(data: MappingProfileCreate, db: Session = Depends(get_db)):
    try:
        # Enforce "only one active version per platform+format" at write time.
        if data.is_active:
            db.query(MappingProfile).filter(
                MappingProfile.platform == data.platform.upper(),
                MappingProfile.format == data.format,
            ).update({"is_active": False})

        profile = MappingProfile(
            platform=data.platform.upper(),
            format=data.format,
            version_label=data.version_label,
            is_active=data.is_active,
            detection_rules=data.detection_rules,
            notes=data.notes,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return profile
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except Exception as e:
        db.rollback()
        print("Message Error:", e)
        raise HTTPException(status_code=500, detail="Something went wrong")


@mapping.put("/profiles/{profile_id}")
def update_profile(profile_id: str, data: MappingProfileCreate, db: Session = Depends(get_db)):
    try:
        profile = db.query(MappingProfile).filter(MappingProfile.id == profile_id).one_or_none()
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found")

        if data.is_active:
            db.query(MappingProfile).filter(
                MappingProfile.platform == data.platform.upper(),
                MappingProfile.format == data.format,
                MappingProfile.id != profile_id,
            ).update({"is_active": False})

        profile.platform = data.platform.upper()
        profile.format = data.format
        profile.version_label = data.version_label
        profile.is_active = data.is_active
        profile.detection_rules = data.detection_rules
        profile.notes = data.notes

        db.commit()
        db.refresh(profile)
        return JSONResponse(status_code=200, content={"msg": "Updated Successfully", "id": str(profile.id)})
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print("Message Error:", e)
        raise HTTPException(status_code=500, detail="Something went wrong")


@mapping.delete("/profiles/{profile_id}")
def delete_profile(profile_id: str, db: Session = Depends(get_db)):
    try:
        profile = db.query(MappingProfile).filter(MappingProfile.id == profile_id).one_or_none()
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found")
        db.delete(profile)  # cascades to MappingField rows
        db.commit()
        return JSONResponse(status_code=200, content={"msg": "Deleted Successfully"})
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print("Message Error:", e)
        raise HTTPException(status_code=500, detail="Something went wrong")


# ============================================================
# MappingField CRUD (nested under a profile)
# ============================================================

@mapping.post("/profiles/{profile_id}/fields", response_model=MappingFieldResponse, status_code=201)
def create_field(profile_id: str, data: MappingFieldCreate, db: Session = Depends(get_db)):
    try:
        profile = db.query(MappingProfile).filter(MappingProfile.id == profile_id).one_or_none()
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found")

        field = MappingField(
            mapping_profile_id=profile_id,
            internal_field=data.internal_field,
            source_field=data.source_field,
            field_role=data.field_role,
            required=data.required,
            transform=data.transform,
        )
        db.add(field)
        db.commit()
        db.refresh(field)
        return field
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print("Message Error:", e)
        raise HTTPException(status_code=500, detail="Something went wrong")


@mapping.put("/fields/{field_id}")
def update_field(field_id: str, data: MappingFieldCreate, db: Session = Depends(get_db)):
    try:
        field = db.query(MappingField).filter(MappingField.id == field_id).one_or_none()
        if field is None:
            raise HTTPException(status_code=404, detail="Field not found")

        field.internal_field = data.internal_field
        field.source_field = data.source_field
        field.field_role = data.field_role
        field.required = data.required
        field.transform = data.transform

        db.commit()
        db.refresh(field)
        return JSONResponse(status_code=200, content={"msg": "Updated Successfully", "id": str(field.id)})
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print("Message Error:", e)
        raise HTTPException(status_code=500, detail="Something went wrong")


@mapping.delete("/fields/{field_id}")
def delete_field(field_id: str, db: Session = Depends(get_db)):
    try:
        field = db.query(MappingField).filter(MappingField.id == field_id).one_or_none()
        if field is None:
            raise HTTPException(status_code=404, detail="Field not found")
        db.delete(field)
        db.commit()
        return JSONResponse(status_code=200, content={"msg": "Deleted Successfully"})
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database is not reachable")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print("Message Error:", e)
        raise HTTPException(status_code=500, detail="Something went wrong")


# ============================================================
# Preview / dry-run — catches a broken mapping BEFORE a real
# conversion runs, instead of discovering it in a wrong PO total.
# ============================================================

@mapping.post("/preview")
async def preview_mapping(
    platform: str,
    format: str,
    sample_file: UploadFile = File(...),
    max_rows: int = 5,
    db: Session = Depends(get_db),
):
    """
    Resolve the first `max_rows` rows of an uploaded sample file against the
    ACTIVE profile for platform+format, without building any PO/XML output.
    Surfaces missing-required-field errors immediately instead of silently
    zeroing them out downstream.
    """
    try:
        profile = load_active_profile(db, platform=platform, format=format)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

    resolver = FieldResolver(profile)

    content = await sample_file.read()

    if format in ("xml", "zip_xml"):
        try:
            root = ET.fromstring(content)
        except ET.ParseError as e:
            raise HTTPException(status_code=400, detail=f"Could not parse XML: {e}")
        rows = root.findall("row")[:max_rows]
    else:
        raise HTTPException(status_code=400, detail=f"Preview for format '{format}' not implemented yet")

    internal_fields = [f.internal_field for f in profile.fields]
    results = []
    errors = []

    for i, row in enumerate(rows):
        resolved = {}
        for internal_field in internal_fields:
            try:
                resolved[internal_field] = resolver.get(row, internal_field)
            except MissingRequiredFieldError as e:
                errors.append({"row_index": i, "error": str(e)})
                resolved[internal_field] = None
        results.append(resolved)

    return {
        "profile": {
            "platform": profile.platform,
            "format": profile.format,
            "version_label": profile.version_label,
        },
        "rows_previewed": len(results),
        "resolved_rows": results,
        "errors": errors,
        "ok": len(errors) == 0,
    }
