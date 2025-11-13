"""FastAPI dashboard for Project 10.

This service exposes recent pipeline metrics stored in PostgreSQL. It is
intended to run in Docker Swarm with secrets and configs supplied at runtime.
"""

from __future__ import annotations

import logging
import logging.config
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import quote_plus

from fastapi import FastAPI, HTTPException
from psycopg import connect
from psycopg.errors import OperationalError
from psycopg.rows import dict_row

DEFAULT_LIMIT = int(os.getenv("DASHBOARD_LIMIT", "10"))
DEFAULT_DB_HOST = os.getenv("DATABASE_HOST", "db")
DEFAULT_DB_NAME = os.getenv("DATABASE_NAME", "analytics")
DEFAULT_DB_USER = os.getenv("DATABASE_USER", "pipeline")
LOGGING_CONFIG_PATH = os.getenv("LOGGING_CONFIG", "logging.ini")


def _configure_logging() -> logging.Logger:
    config_path = Path(LOGGING_CONFIG_PATH)
    if config_path.exists():
        try:
            logging.config.fileConfig(config_path, disable_existing_loggers=False)
        except Exception as exc:  # pragma: no cover - defensive
            logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
            logging.getLogger(__name__).warning("Failed to load logging config %s: %s", config_path, exc)
    else:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    return logging.getLogger("dashboard")


def _read_secret(path_var: str, fallback_var: str | None = None) -> str | None:
    secret_path = os.getenv(path_var)
    if secret_path:
        try:
            return Path(secret_path).read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            log.warning("Secret file %s not found", secret_path)
        except OSError as exc:
            log.warning("Unable to read secret file %s: %s", secret_path, exc)
    if fallback_var:
        value = os.getenv(fallback_var)
        if value:
            return value.strip()
    return None


def _build_db_dsn() -> str:
    password = _read_secret("DB_PASSWORD_FILE", fallback_var="DB_PASSWORD") or ""
    host = os.getenv("DATABASE_HOST", DEFAULT_DB_HOST)
    dbname = os.getenv("DATABASE_NAME", DEFAULT_DB_NAME)
    user = os.getenv("DATABASE_USER", DEFAULT_DB_USER)
    quoted_password = quote_plus(password)
    return f"postgresql://{user}:{quoted_password}@{host}:5432/{dbname}"


log = _configure_logging()
DATABASE_URL = os.getenv("DATABASE_URL", _build_db_dsn())

app = FastAPI(title="Project 10 Pipeline Dashboard")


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
        log.error("Dashboard could not reach database: %s", exc)
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return [_format_row(row) for row in rows]


@app.get("/")
def root() -> Dict[str, str]:
    return {"message": "Welcome to the Project 10 pipeline dashboard."}


@app.get("/healthz")
def healthcheck() -> Dict[str, str]:
    _fetch_recent(limit=1)
    return {"status": "ok"}


@app.get("/recent")
def recent(limit: int = DEFAULT_LIMIT) -> Dict[str, Any]:
    limit = max(1, min(limit, 100))
    results = _fetch_recent(limit)
    return {"count": len(results), "results": results}
