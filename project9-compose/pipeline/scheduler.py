"""Pipeline worker for Project 9.

Fetches data, transforms it, and writes results into PostgreSQL. Runs on a
configurable interval while emitting logs that Compose can collect.
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import psycopg
from psycopg.types.json import Json

from pipeline.fetch_data import FetchError, fetch_raw
from pipeline.transform import transform

FETCH_INTERVAL = int(os.getenv("FETCH_INTERVAL", "180"))
DB_DSN = os.getenv("DB_DSN", "postgresql://pipeline:pipeline@db:5432/analytics")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline")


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
