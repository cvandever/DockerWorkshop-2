"""FastAPI dashboard for Project 9.

This service reads the latest metrics produced by the pipeline and makes
student-friendly endpoints available for quick inspection.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from psycopg import connect
from psycopg.errors import OperationalError
from psycopg.rows import dict_row

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://pipeline:pipeline@db:5432/analytics")
DEFAULT_LIMIT = int(os.getenv("DASHBOARD_LIMIT", "10"))

app = FastAPI(title="Pipeline Metrics Dashboard")


def _normalize_timestamp(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    return value


def _format_row(row: Dict[str, Any]) -> Dict[str, Any]:
    formatted = dict(row)
    for key in ("collected_at", "loaded_at", "created_at"):
        if key in formatted:
            formatted[key] = _normalize_timestamp(formatted[key])
    return formatted


def _fetch_recent(limit: int) -> List[Dict[str, Any]]:
    try:
        with connect(DATABASE_URL, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, collected_at, loaded_at, payload, created_at
                    FROM analytics.metrics
                    ORDER BY collected_at DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                rows = cur.fetchall()
    except OperationalError as exc:  # pragma: no cover - requires Postgres
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    return [_format_row(row) for row in rows]


@app.get("/")
def root() -> Dict[str, str]:
    return {"message": "Welcome to the Project 9 pipeline dashboard."}


@app.get("/healthz")
def healthcheck() -> Dict[str, str]:
    """Lightweight readiness probe for Compose health checks."""
    _fetch_recent(limit=1)
    return {"status": "ok"}


@app.get("/recent")
def recent(limit: int = DEFAULT_LIMIT) -> Dict[str, Any]:
    """Return the latest pipeline records stored in PostgreSQL."""
    limit = max(1, min(limit, 100))
    results = _fetch_recent(limit)

    return {"count": len(results), "results": results}
