"""Lightweight data fetcher for Project 8.

The goal is to pull JSON structures from an external API (or mock service)
and return them to the scheduler. Intentionally simple to keep the focus on
containerization and scheduling.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List

log = logging.getLogger(__name__)

PACKAGE_ROOT = Path(__file__).resolve().parent
SAMPLE_DATA: List[Dict[str, Any]] = [
    {"id": 1, "name": "widget", "category": "hardware", "price": 9.99, "quantity": 12, "supplier": "TechCorp", "sku": "WDG-001"},
    {"id": 2, "name": "gadget", "category": "electronics", "price": 14.5, "quantity": 7, "supplier": "ElectroSupply", "sku": "GDG-002"},
    {"id": 3, "name": "doodad", "category": "accessories", "price": 4.25, "quantity": 30, "supplier": "PartsMart", "sku": "DOD-003"},
    {"id": 4, "name": "gizmo", "category": "electronics", "price": 24.99, "quantity": 15, "supplier": "TechCorp", "sku": "GZM-004"},
    {"id": 5, "name": "thingamajig", "category": "hardware", "price": 12.75, "quantity": 22, "supplier": "BuildSupply", "sku": "THG-005"},
    {"id": 6, "name": "whatsit", "category": "accessories", "price": 6.50, "quantity": 45, "supplier": "PartsMart", "sku": "WTS-006"},
    {"id": 7, "name": "doohickey", "category": "tools", "price": 18.00, "quantity": 8, "supplier": "ToolDepot", "sku": "DHK-007"},
    {"id": 8, "name": "contraption", "category": "machinery", "price": 199.99, "quantity": 3, "supplier": "IndustrialPro", "sku": "CTR-008"},
    {"id": 9, "name": "apparatus", "category": "laboratory", "price": 89.50, "quantity": 5, "supplier": "LabEquip", "sku": "APP-009"},
    {"id": 10, "name": "mechanism", "category": "hardware", "price": 33.25, "quantity": 18, "supplier": "BuildSupply", "sku": "MCH-010"},
]


class FetchError(RuntimeError):
    """Raised when the upstream source cannot be reached."""


def _resolve_local_path(candidate: str) -> Path:
    path = Path(candidate)
    return path if path.is_absolute() else PACKAGE_ROOT / path


def _load_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise FetchError(f"Local data file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise FetchError(f"Local data file is not valid JSON: {path}") from exc


def fetch_raw(source_url: str | None = None) -> List[Dict[str, Any]]:
    """Fetch raw JSON data from a bundled sample or a local JSON file.

    Provide a path via argument, `SOURCE_FILE`, or `SOURCE_URL` to load external
    data. Relative paths resolve inside the `pipeline/` package directory. When
    no path is supplied, a small in-memory sample dataset is returned.
    """

    candidate = source_url or os.getenv("SOURCE_FILE") or os.getenv("SOURCE_URL")

    if candidate:
        if candidate.startswith(("http://", "https://")):
            raise FetchError("Remote URLs are not supported. Provide a local JSON file path.")

        path = _resolve_local_path(candidate)
        log.info("Loading data from local file %s", path)
        payload = _load_json(path)
    else:
        log.info("Using bundled sample dataset")
        payload = SAMPLE_DATA

    if isinstance(payload, dict):
        # Wrap single payloads into a list to normalize the shape
        return [payload]
    if isinstance(payload, list):
        return payload

    raise FetchError(f"Unexpected payload type: {type(payload).__name__}")
