"""Minimal scheduler for Project 8.

This script mimics a cron-like workflow by running the pipeline on a
configurable interval. Students can adjust the interval, add retry logic,
or extend logging. The default configuration is intentionally simple.
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime

from pipeline.fetch_data import FetchError, fetch_raw
from pipeline.transform import transform

OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output")
LOG_DIR = os.getenv("LOG_DIR", "logs")
FETCH_INTERVAL = int(os.getenv("FETCH_INTERVAL", "300"))  # seconds

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join(LOG_DIR, "pipeline.log"), mode="a"),
    ],
)

log = logging.getLogger("scheduler")


def run_once() -> None:
    log.info("Starting pipeline run")
    try:
        raw = fetch_raw()
    except FetchError as exc:
        log.error("Skipping run: %s", exc)
        return
    frame = transform(raw)
    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    destination = os.path.join(OUTPUT_DIR, f"data-{timestamp}.csv")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    frame.to_csv(destination, index=False)
    log.info("Pipeline run complete -> %s", destination)


if __name__ == "__main__":
    os.makedirs(LOG_DIR, exist_ok=True)

    run_once()

    while True:
        log.info("Sleeping for %s seconds", FETCH_INTERVAL)
        time.sleep(FETCH_INTERVAL)
        run_once()
