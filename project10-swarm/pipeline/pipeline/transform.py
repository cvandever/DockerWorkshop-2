"""Transformation helpers plugged into the Project 10 pipeline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List

import pandas as pd


def _flatten(record: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    flattened: Dict[str, Any] = {}
    for key, value in record.items():
        full_key = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
        if isinstance(value, dict):
            flattened.update(_flatten(value, prefix=full_key))
        else:
            flattened[full_key] = value
    return flattened


def transform(records: Iterable[Dict[str, Any]]) -> pd.DataFrame:
    normalized: List[Dict[str, Any]] = []
    for record in records:
        flattened = _flatten(record)
        flattened["collected_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        normalized.append(flattened)

    if not normalized:
        return pd.DataFrame(
            [
                {
                    "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "note": "no data",
                }
            ]
        )

    frame = pd.DataFrame(normalized)
    return frame.reindex(sorted(frame.columns), axis=1)
