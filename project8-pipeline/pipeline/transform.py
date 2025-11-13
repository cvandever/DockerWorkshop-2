"""Simple transformation utilities for Project 8."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Iterable, List

import pandas as pd


def _flatten_record(record: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    """Flatten nested dictionaries one level deep for easier tabular export."""

    flattened: Dict[str, Any] = {}
    for key, value in record.items():
        full_key = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
        if isinstance(value, dict):
            flattened.update(_flatten_record(value, prefix=full_key))
        else:
            flattened[full_key] = value
    return flattened


def transform(raw_records: Iterable[Dict[str, Any]]) -> pd.DataFrame:
    """Convert raw API payload into a tidy Pandas DataFrame.

    The goal for students is to practice cleanup and add their own rules.
    We make a best-effort flattening pass and include a timestamp column so
    outputs are comparable across runs.
    """

    normalized: List[Dict[str, Any]] = []
    for record in raw_records:
        flattened = _flatten_record(record)
        flattened["collected_at"] = datetime.utcnow().isoformat(timespec="seconds")
        normalized.append(flattened)

    if not normalized:
        return pd.DataFrame([{"collected_at": datetime.utcnow().isoformat(timespec="seconds"), "note": "no data"}])

    frame = pd.DataFrame(normalized)
    # Sort columns so outputs are predictable between runs
    return frame.reindex(sorted(frame.columns), axis=1)
