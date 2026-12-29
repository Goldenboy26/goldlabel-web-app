"""Upload audit history using the application's existing SQLAlchemy database.

This module deliberately reuses ``app.database.Base`` and
``app.database.SessionLocal``. It does not create another engine, database
URL, or connection pool.

Place this file at the project root (next to the ``app`` package), or adjust
its import in ``routers/converter.py`` to match its actual package location.
"""

from __future__ import annotations

import socket
from datetime import datetime
from threading import Lock
from typing import Any, Optional

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
)

from app.database import Base, SessionLocal


class UploadHistory(Base):
    """One history row for each uploaded file and conversion attempt."""

    __tablename__ = "upload_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    hostname = Column(String(255), nullable=True, index=True)
    client_ip = Column(String(45), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    converter = Column(String(100), nullable=False, index=True)
    file_size = Column(BigInteger, nullable=True)
    status = Column(String(20), nullable=False, default="PROCESSING", index=True)
    message = Column(Text, nullable=True)
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        index=True,
    )
    completed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_upload_history_host_created", "hostname", "created_at"),
    )


_table_lock = Lock()
_table_initialized = False


def ensure_upload_history_table() -> None:
    """Create only the audit table on the existing application's DB if absent.

    Uses a SessionLocal session to obtain the existing application's bind.
    No new engine or connection string is created.
    """
    global _table_initialized

    if _table_initialized:
        return

    with _table_lock:
        if _table_initialized:
            return

        with SessionLocal() as db:
            UploadHistory.__table__.create(bind=db.get_bind(), checkfirst=True)

        _table_initialized = True


def get_client_hostname(client_ip: Optional[str]) -> Optional[str]:
    """Resolve the workstation hostname from its IP using reverse DNS.

    Returns None if no IP is supplied or DNS has no PTR record for it.
    """
    if not client_ip:
        return None

    try:
        hostname = socket.gethostbyaddr(client_ip)[0]
        return hostname.rstrip(".").lower() or None
    except (socket.herror, socket.gaierror, OSError):
        return None


def start_upload_log(
    *,
    hostname: Optional[str],
    client_ip: Optional[str],
    filename: Optional[str],
    converter: str,
    file_size: Optional[int] = None,
) -> int:
    """Insert a PROCESSING row and return its primary key."""
    ensure_upload_history_table()

    record = UploadHistory(
        hostname=hostname[:255] if hostname else None,
        client_ip=client_ip[:45] if client_ip else None,
        filename=(filename or "unnamed-upload")[:255],
        converter=(converter or "UNKNOWN")[:100],
        file_size=file_size,
        status="PROCESSING",
    )

    with SessionLocal() as db:
        db.add(record)
        db.commit()
        db.refresh(record)
        return record.id


def finish_upload_log(
    log_id: int,
    *,
    status: str,
    message: Optional[str] = None,
) -> bool:
    """Set the final status and message for an existing history row."""
    normalized_status = (status or "ERROR").upper()
    if normalized_status not in {"SUCCESS", "FAILED", "ERROR"}:
        raise ValueError("Final status must be SUCCESS, FAILED, or ERROR.")

    ensure_upload_history_table()

    with SessionLocal() as db:
        record = db.get(UploadHistory, log_id)
        if record is None:
            return False

        record.status = normalized_status
        record.message = message[:4000] if message else None
        record.completed_at = datetime.now()
        db.commit()
        return True


def get_upload_history(
    *,
    limit: int = 100,
    hostname: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Return recent history as dictionaries (safe after the DB session closes)."""
    ensure_upload_history_table()
    safe_limit = max(1, min(int(limit), 1000))

    with SessionLocal() as db:
        query = db.query(UploadHistory)
        if hostname:
            query = query.filter(UploadHistory.hostname == hostname.lower())

        records = query.order_by(UploadHistory.created_at.desc()).limit(safe_limit).all()

        return [
            {
                "id": row.id,
                "hostname": row.hostname,
                "client_ip": row.client_ip,
                "filename": row.filename,
                "converter": row.converter,
                "file_size": row.file_size,
                "status": row.status,
                "message": row.message,
                "created_at": row.created_at,
                "completed_at": row.completed_at,
            }
            for row in records
        ]
