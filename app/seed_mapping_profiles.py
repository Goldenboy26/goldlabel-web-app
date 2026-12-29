"""
One-off seed script. Run once (e.g. `python -m backend.seed_mapping_profiles`)
to populate MappingProfile/MappingField for SM's two known XML schema
versions — the original ("v1", used by sm_v1_sap_xml before today) and the
current SAP export ("v2", the one that broke sm_v1_sap_xml).

This is intentionally the FIRST profile pair created — it's the pilot
converter from the roadmap (Phase 2), seeded from real fixtures rather than
guessed at.
"""
from app.database import SessionLocal
from app.models.mapping_models import MappingProfile, MappingField


# ---------------------------------------------------------------
# v1 — the ORIGINAL schema (DocumentType / SKUMatCode / BuyQty / ...)
# Kept so any v1-shaped files that still show up can still be converted,
# just by switching which profile is active — no code change either way.
# ---------------------------------------------------------------
V1_FIELDS = [
    # internal_field          source_field          role          required  transform
    ("document_type",         "DocumentType",        "header_key", False,   None),
    ("company_name",           "CompanyName",          "header_key", False,   None),
    ("post_date",              "PostDate",             "header_key", True,    None),
    ("post_time",               "PostTime",              "header_key", False,   None),
    ("vendor_name",             "VendorName",            "header_key", False,   None),
    ("vendor_code",             "VendorCode",            "header_key", False,   None),
    ("terms_discount",          "TermsDiscount",         "header_key", False,   None),
    ("site_code",               "SiteCode",              "header_key", False,   None),
    ("site_name",               "SiteName",              "header_key", True,    None),
    ("site_address",            "SiteAddress",           "header_key", False,   None),
    ("site_tin",                "SiteTIN",               "header_key", False,   None),
    ("document_number",         "DocumentNumber",        "header_key", True,    None),
    ("date_entry",              "DateEntry",             "header_key", False,   None),
    ("date_cancel",             "DateCancel",            "header_key", False,   None),
    ("date_receipt",            "DateReceipt",           "header_key", False,   None),
    ("delivery_message",        "DeliveryMessage",       "header_key", False,   None),
    ("total_amount",            "TotalAmount",           "header_key", False,   "strip_commas"),

    ("article_code",            "SKUMatCode",            "body_field", True,    None),
    ("qty",                     "BuyQty",                "body_field", True,    None),
    ("unit_of_measure",         "BuyUM",                 "body_field", False,   None),
    ("upc",                     "UPC",                   "body_field", False,   None),
    ("package",                 "Package",               "body_field", False,   None),
    ("sell_unit_of_measure",    "SellUM",                "body_field", False,   None),
]

# ---------------------------------------------------------------
# v2 — the CURRENT SAP export (DocumentTitle / ArticleCode / Qty / ...)
# This is the schema that caused the sm_v1_sap_xml bug: same converter,
# renamed tags. Once the pilot converter reads through the resolver, this
# profile being active is the ENTIRE fix — no Python touched.
# ---------------------------------------------------------------
V2_FIELDS = [
    ("document_type",          "DocumentTitle",         "header_key", False,   None),
    ("company_name",            "CompanyName",           "header_key", False,   None),
    ("post_date",                "PostDate",              "header_key", True,    None),
    ("post_time",                 "PostTime",               "header_key", False,   None),  # not present in v2 sample; stays empty
    ("vendor_name",               "VendorName",             "header_key", False,   None),
    ("vendor_code",               "VendorCode",             "header_key", False,   None),
    ("terms_discount",            "TermsDiscount",          "header_key", False,   None),
    ("site_code",                 "SiteCode",               "header_key", False,   None),
    ("site_name",                 "SiteName",               "header_key", True,    None),
    ("site_address",              "SiteAddress",            "header_key", False,   None),
    ("site_tin",                  "SiteTIN",                "header_key", False,   None),
    ("document_number",           "PONo",                   "header_key", True,    None),
    ("date_entry",                "CreationDate",           "header_key", False,   None),
    ("date_cancel",               "CancelDate",             "header_key", False,   None),
    ("date_receipt",              "DeliveryDate",           "header_key", False,   None),
    ("delivery_message",          "OrderType",              "header_key", False,   None),
    ("total_amount",              "TotalAmount",            "header_key", False,   "strip_commas"),

    ("article_code",              "ArticleCode",            "body_field", True,    None),
    ("qty",                       "Qty",                    "body_field", True,    None),
    ("unit_of_measure",           "UOM",                    "body_field", False,   None),
    ("upc",                       "Barcode",                "body_field", False,   None),
    ("package",                   "Package",                "body_field", False,   None),
    ("sell_unit_of_measure",      "SellUOM",                "body_field", False,   None),
]


def seed():
    db = SessionLocal()
    try:
        existing = (
            db.query(MappingProfile)
            .filter(MappingProfile.platform == "SM", MappingProfile.format == "xml")
            .count()
        )
        if existing:
            print(f"SM/xml profiles already exist ({existing} found) — skipping seed. "
                  f"Delete them first if you want to reseed.")
            return

        v1_profile = MappingProfile(
            platform="SM",
            format="xml",
            version_label="v1",
            is_active=False,  # v2 is the current live schema
            detection_rules='{"require_tags": ["DocumentType", "SKUMatCode"]}',
            notes="Original schema, used before the 2026-09 SAP export change.",
        )
        db.add(v1_profile)
        db.flush()  # get v1_profile.id without committing yet

        for internal_field, source_field, role, required, transform in V1_FIELDS:
            db.add(MappingField(
                mapping_profile_id=v1_profile.id,
                internal_field=internal_field,
                source_field=source_field,
                field_role=role,
                required=required,
                transform=transform,
            ))

        v2_profile = MappingProfile(
            platform="SM",
            format="xml",
            version_label="v2",
            is_active=True,  # this is the current live schema
            detection_rules='{"require_tags": ["PONo", "ArticleCode"]}',
            notes="Current SAP export schema (as of 2026-09-21). Renamed several tags "
                  "from v1 — this profile is why sm_v1_sap_xml no longer needs a code change.",
        )
        db.add(v2_profile)
        db.flush()

        for internal_field, source_field, role, required, transform in V2_FIELDS:
            db.add(MappingField(
                mapping_profile_id=v2_profile.id,
                internal_field=internal_field,
                source_field=source_field,
                field_role=role,
                required=required,
                transform=transform,
            ))

        db.commit()
        print("Seeded SM/xml v1 and v2 mapping profiles successfully.")
        print(f"  v1 id: {v1_profile.id} (inactive)")
        print(f"  v2 id: {v2_profile.id} (ACTIVE)")

    except Exception as e:
        db.rollback()
        print(f"Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
