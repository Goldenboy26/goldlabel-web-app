import os
import inspect as _otmf_inspect
import uuid as _otmf_uuid
import socket


OTMF_PLATFORMS = {"tiktok", "shopee", "lazada"}
OTMF_COUNTER_KEY = os.getenv("OTMF_COUNTER_KEY", "MARKETPLACE")


def _get_otmf_models():
    """Load ORM models lazily so non-marketplace converters remain unaffected."""
    from  app.models.otmf_models import OTMFCounter, OTMFTransaction, OTMFTransactionHistory
    return OTMFCounter, OTMFTransaction, OTMFTransactionHistory


def _otmf_local_tag(tag):
    """Return an XML tag without a namespace prefix."""
    return str(tag).split("}")[-1].split(":")[-1]


def _otmf_direct_child(parent, tag_name):
    wanted = tag_name.lower()
    for child in list(parent):
        if _otmf_local_tag(child.tag).lower() == wanted:
            return child
    return None


def _otmf_header_value(header, *tag_names):
    """Read a direct header child, matching XML tag names case-insensitively."""
    wanted = {name.lower() for name in tag_names}
    for child in list(header):
        if _otmf_local_tag(child.tag).lower() in wanted:
            return (child.text or "").strip()
    return ""

def _otmf_user_name(user=None):
    if isinstance(user, str):
        value = user.strip()
    elif user is not None:
        value = next(
            (
                getattr(user, attr, None)
                for attr in ("username", "user_name", "email", "id")
                if getattr(user, attr, None) is not None
            ),
            None,
        )
    else:
        value = None

    if not value:
        value = socket.gethostname()

    return str(value)[:100] if value else "UNKNOWN_HOST"


async def _otmf_await(value):
    """Allow SQLAlchemy Session and AsyncSession to use the same service."""
    if _otmf_inspect.isawaitable(value):
        return await value
    return value


async def _otmf_flush(session):
    await _otmf_await(session.flush())


async def _otmf_commit(session):
    await _otmf_await(session.commit())


async def _otmf_rollback(session):
    rollback = getattr(session, "rollback", None)
    if rollback is not None:
        await _otmf_await(rollback())


async def _otmf_execute(session, statement):
    return await _otmf_await(session.execute(statement))


async def update_otmf_sap_status(
    *,
    otmf_no,
    status,
    db_session,
    current_user=None,
    sap_doc_entry=None,
    sap_doc_num=None,
    error_message=None,
):
    """Update the SAP result and append an audit-history record."""
    from sqlalchemy import func, select

    _, OTMFTransaction, OTMFTransactionHistory = _get_otmf_models()

    allowed_statuses = {"READY_FOR_SAP", "UPLOADED_TO_SAP", "FAILED_SAP_UPLOAD"}
    status = str(status).upper().strip()
    if status not in allowed_statuses:
        raise ValueError(f"Unsupported OTMF status: {status}")

    created_by = _otmf_user_name(current_user)
    try:
        stmt = (
            select(OTMFTransaction)
            .where(OTMFTransaction.otmf_no == int(otmf_no))
            .with_hint(
                OTMFTransaction.__table__,
                "WITH (UPDLOCK, ROWLOCK)",
                dialect_name="mssql",
            )
        )
        result = await _otmf_execute(db_session, stmt)
        transaction = result.scalar_one_or_none()
        if transaction is None:
            raise ValueError(f"OTMF number {otmf_no} was not found.")

        transaction.status = status
        if sap_doc_entry is not None:
            transaction.sap_doc_entry = int(sap_doc_entry)
        if sap_doc_num is not None:
            transaction.sap_doc_num = int(sap_doc_num)
        if status == "UPLOADED_TO_SAP":
            transaction.sap_uploaded_at = func.sysdatetime()
        transaction.error_message = str(error_message)[:2000] if error_message else None

        db_session.add(
            OTMFTransactionHistory(
                transaction_id=transaction.id,
                status=status,
                remarks=(
                    str(error_message)[:1000]
                    if error_message
                    else "SAP upload status updated. "
                         f"DocEntry={sap_doc_entry}; DocNum={sap_doc_num}."
                ),
                created_by=created_by,
            )
        )
        await _otmf_commit(db_session)
    except Exception:
        await _otmf_rollback(db_session)
        raise
