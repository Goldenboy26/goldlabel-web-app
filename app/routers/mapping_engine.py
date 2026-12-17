"""
Core field-resolution engine for the Mapping Profile system.

Converters stop calling getName(row, 'HardcodedTag') directly. Instead they
resolve an internal_field (e.g. 'article_code') through the active
MappingProfile for that platform/format, which points at whatever the
source tag/column is actually called in that schema version.

Usage:
    profile = load_active_profile(db, platform="SM", format="xml")
    resolver = FieldResolver(profile)

    sku_key = resolver.get(row, "article_code")          # raises if required+missing
    qty = resolver.get_float(row, "qty", default=0.0)
"""
import json
from datetime import datetime
from typing import Optional, Any
from sqlalchemy.orm import Session
from app.models.mapping_models import MappingProfile, MappingField


class MissingRequiredFieldError(Exception):
    def __init__(self, internal_field: str, source_field: str, profile_label: str):
        self.internal_field = internal_field
        self.source_field = source_field
        self.profile_label = profile_label
        super().__init__(
            f"Required field '{internal_field}' (source tag '{source_field}') "
            f"was missing or empty in profile '{profile_label}'."
        )


class NoActiveProfileError(Exception):
    pass


# ---------------------------------------------------------------
# Named transforms — small, deliberately non-arbitrary, so the
# mapping stays editable from the UI rather than needing code.
# ---------------------------------------------------------------

def _t_strip_commas(value: str) -> str:
    return value.replace(",", "") if value else value


def _t_date_mmddyyyy_to_iso(value: str) -> str:
    if not value:
        return value
    try:
        return datetime.strptime(value, "%m/%d/%Y").strftime("%Y-%m-%d")
    except ValueError:
        return value  # leave as-is rather than raising on a bad/unexpected date string


def _t_upper(value: str) -> str:
    return value.upper() if value else value


def _t_strip(value: str) -> str:
    return value.strip() if value else value


TRANSFORMS = {
    "strip_commas": _t_strip_commas,
    "date_mmddyyyy_to_iso": _t_date_mmddyyyy_to_iso,
    "upper": _t_upper,
    "strip": _t_strip,
}


def apply_transform(value: str, transform_name: Optional[str]) -> str:
    if not transform_name:
        return value
    fn = TRANSFORMS.get(transform_name)
    if fn is None:
        return value  # unknown transform name — don't crash, just pass through
    return fn(value)


# ---------------------------------------------------------------
# Row access — one function per source format. Add more here as
# new formats are onboarded (the resolver above stays unchanged).
# ---------------------------------------------------------------

def _read_xml_row(row, source_field: str) -> str:
    """row is an xml.etree.ElementTree.Element (e.g. <row>...</row>)."""
    elem = row.find(source_field)
    if elem is not None and elem.text is not None:
        return elem.text.strip()
    return ""


def _read_dict_row(row: dict, source_field: str) -> str:
    """row is a plain dict (e.g. from a pandas .to_dict() record, or CSV DictReader)."""
    value = row.get(source_field, "")
    return str(value).strip() if value is not None else ""


ROW_READERS = {
    "xml": _read_xml_row,
    "zip_xml": _read_xml_row,
    "excel": _read_dict_row,
    "csv": _read_dict_row,
}


# ---------------------------------------------------------------
# Profile loading
# ---------------------------------------------------------------

def load_active_profile(db: Session, platform: str, format: str) -> MappingProfile:
    profile = (
        db.query(MappingProfile)
        .filter(
            MappingProfile.platform == platform.upper(),
            MappingProfile.format == format,
            MappingProfile.is_active == True,  # noqa: E712
        )
        .first()
    )
    if profile is None:
        raise NoActiveProfileError(
            f"No active MappingProfile found for platform='{platform}', format='{format}'."
        )
    return profile


def detect_profile(db: Session, platform: str, format: str, sample_row) -> MappingProfile:
    """
    Try to auto-select the correct profile version by checking each profile's
    detection_rules against a sample row. Falls back to load_active_profile()
    if no rule matches or no rules are configured (Phase 5 — optional).

    detection_rules JSON shape: {"require_tags": ["PONo", "ArticleCode"]}
    A profile matches if ALL of its require_tags are present (non-empty) in the sample row.
    """
    candidates = (
        db.query(MappingProfile)
        .filter(MappingProfile.platform == platform.upper(), MappingProfile.format == format)
        .all()
    )

    reader = ROW_READERS.get(format)
    if reader is None:
        raise ValueError(f"Unsupported format for detection: {format}")

    for profile in candidates:
        if not profile.detection_rules:
            continue
        try:
            rules = json.loads(profile.detection_rules)
        except (json.JSONDecodeError, TypeError):
            continue

        require_tags = rules.get("require_tags", [])
        if not require_tags:
            continue

        if all(reader(sample_row, tag) for tag in require_tags):
            return profile

    # No rule matched — fall back to whatever's marked active
    return load_active_profile(db, platform, format)


# ---------------------------------------------------------------
# Resolver
# ---------------------------------------------------------------

class FieldResolver:
    def __init__(self, profile: MappingProfile):
        self.profile = profile
        self.reader = ROW_READERS.get(profile.format)
        if self.reader is None:
            raise ValueError(f"Unsupported format: {profile.format}")

        self._field_map: dict[str, MappingField] = {
            f.internal_field: f for f in profile.fields
        }

    def get(self, row, internal_field: str, default: str = "") -> str:
        field = self._field_map.get(internal_field)
        if field is None:
            # Field isn't mapped at all for this profile — treat as optional/missing.
            return default

        raw = self.reader(row, field.source_field)
        value = apply_transform(raw, field.transform)

        if field.required and not value:
            raise MissingRequiredFieldError(
                internal_field=internal_field,
                source_field=field.source_field,
                profile_label=f"{self.profile.platform} / {self.profile.format} / {self.profile.version_label}",
            )

        return value or default

    def get_float(self, row, internal_field: str, default: float = 0.0) -> float:
        raw = self.get(row, internal_field, default="")
        if not raw:
            return default
        try:
            return float(raw.replace(",", ""))
        except ValueError:
            return default

    def fields_by_role(self, role: str) -> list[str]:
        """Return internal_field names registered with a given role, in insertion order."""
        return [f.internal_field for f in self.profile.fields if f.field_role == role]
