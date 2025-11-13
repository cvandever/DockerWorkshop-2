"""Pipeline worker for Project 10.

Fetches data, transforms it, and writes results into PostgreSQL. Designed to
run inside Docker Swarm as a replicated service.
"""

from __future__ import annotations

import logging
import logging.config
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import pandas as pd
import psycopg
from psycopg.types.json import Json

from pipeline.fetch_data import FetchError, fetch_raw
from pipeline.transform import transform

FETCH_INTERVAL = int(os.getenv("FETCH_INTERVAL", "180"))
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
            logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
            logging.getLogger(__name__).warning("Failed to load logging config %s: %s", config_path, exc)
    else:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    return logging.getLogger("pipeline")


log = _configure_logging()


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
    password = _read_secret("DB_PASSWORD_FILE", fallback_var="DB_PASSWORD")
    host = os.getenv("DATABASE_HOST", DEFAULT_DB_HOST)
    dbname = os.getenv("DATABASE_NAME", DEFAULT_DB_NAME)
    user = os.getenv("DATABASE_USER", DEFAULT_DB_USER)
    if not password:
        log.warning("Database password not provided; defaulting to empty password")
        password = ""
    quoted_password = quote_plus(password)
    return f"postgresql://{user}:{quoted_password}@{host}:5432/{dbname}"


DB_DSN = os.getenv("DB_DSN", _build_db_dsn())


SCHEMA_SQL = """
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE TABLE IF NOT EXISTS analytics.metrics (
    id BIGSERIAL PRIMARY KEY,
    collected_at TIMESTAMPTZ NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

_schema_ready = False


def _ensure_schema() -> None:
    global _schema_ready  # noqa: PLW0603
    if _schema_ready:
        return

    log.info("Ensuring analytics schema exists")
    try:
        with psycopg.connect(DB_DSN, autocommit=True) as conn:
            with conn.cursor() as cur:
                statements = (stmt.strip() for stmt in SCHEMA_SQL.strip().split(";"))
                for statement in statements:
                    if not statement:
                        continue
                    cur.execute(statement)
    except psycopg.DatabaseError as exc:  # pragma: no cover - requires Postgres
        log.error("Failed to ensure database schema: %s", exc)
        raise
    else:
        _schema_ready = True


def _parse_timestamp(value: Any) -> datetime:
    if isinstance(value, pd.Timestamp):
        value = value.to_pydatetime()
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    if isinstance(value, str):
        normalized = value.replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError:
            log.warning("Could not parse timestamp %s; defaulting to current time", value)
            return datetime.now(timezone.utc)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    log.warning("Unexpected timestamp type %s; defaulting to current time", type(value).__name__)
    return datetime.now(timezone.utc)


def _normalize_payload_value(value: Any) -> Any:
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime().isoformat()
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    return value


def write_to_db(frame: pd.DataFrame) -> None:
    if frame.empty:
        log.warning("Nothing to write to database; dataframe is empty")
        return

    log.info("Writing %s rows to analytics database", len(frame))
    records = []
    for row in frame.to_dict(orient="records"):
        row_copy = dict(row)
        collected = _parse_timestamp(row_copy.pop("collected_at", datetime.now(timezone.utc)))
        loaded = _parse_timestamp(row_copy.pop("loaded_at", datetime.now(timezone.utc)))
        payload = {key: _normalize_payload_value(val) for key, val in row_copy.items()}
        records.append(
            {
                "collected_at": collected,
                "loaded_at": loaded,
                "payload": Json(payload),
            }
        )

    insert_sql = (
        "INSERT INTO analytics.metrics (collected_at, loaded_at, payload) "
        "VALUES (%(collected_at)s, %(loaded_at)s, %(payload)s)"
    )

    with psycopg.connect(DB_DSN, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.executemany(insert_sql, records)


def run_once() -> None:
    log.info("Starting pipeline run")
    _ensure_schema()
    try:
        raw = fetch_raw()
    except FetchError as exc:
        log.error("Skipping run: %s", exc)
        return
    frame = transform(raw)
    frame["loaded_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    write_to_db(frame)
    log.info("Pipeline run completed successfully")


if __name__ == "__main__":
    run_once()
    while True:
        log.info("Sleeping for %s seconds", FETCH_INTERVAL)
        time.sleep(FETCH_INTERVAL)
        run_once()
