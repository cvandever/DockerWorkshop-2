"""Quick smoke tests for the Project 7 FastAPI debugging exercise.

Run this script while the container is active to gather fast signals about
endpoint health, latency, and container logs. Any non-200 response, timeout,
or exception is a lead to investigate with Docker tools.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import textwrap
import time
from typing import Any, Dict, List, Optional

import httpx

DEFAULT_BASE_URL = os.getenv("FASTAPI_DEBUG_BASE", "http://localhost:8000")

TESTS: List[Dict[str, Any]] = [
    {"name": "root", "path": "/", "timeout": 3.0, "allow_error": False},
    {"name": "cache-hit", "path": "/items/1", "timeout": 3.0, "allow_error": False},
    {"name": "cache-miss", "path": "/items/402", "timeout": 3.0, "allow_error": False},
    {"name": "slow", "path": "/slow", "timeout": 8.0, "allow_error": False},
    {"name": "crash", "path": "/crash", "timeout": 3.0, "allow_error": True},
]


def tail_logs(container: str, lines: int = 25) -> str:
    """Return the last few log lines for the container (best effort)."""

    try:
        result = subprocess.run(
            ["docker", "logs", "--tail", str(lines), container],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return "Docker CLI not available; skipping log tail."

    if result.returncode != 0:
        return textwrap.dedent(
            f"""
            Unable to read logs for container '{container}'.
            - exit code: {result.returncode}
            - stderr: {result.stderr.strip()}
            """
        ).strip()

    return result.stdout.strip()


def format_payload(payload: Any) -> str:
    if isinstance(payload, dict):
        return json.dumps(payload, indent=2)[:250]
    return str(payload)[:250]


def run_checks(base_url: str, include_crash: bool, api_key: Optional[str]) -> List[Dict[str, Any]]:
    headers: Dict[str, str] = {}
    if api_key:
        headers["x-api-key"] = api_key

    selected = [t for t in TESTS if include_crash or t["name"] != "crash"]

    results: List[Dict[str, Any]] = []
    with httpx.Client(base_url=base_url, headers=headers) as client:
        for spec in selected:
            start = time.perf_counter()
            try:
                response = client.get(spec["path"], timeout=spec["timeout"])
                try:
                    payload: Any = response.json()
                except json.JSONDecodeError:
                    payload = response.text[:200]

                results.append(
                    {
                        "name": spec["name"],
                        "status": response.status_code,
                        "elapsed_ms": round((time.perf_counter() - start) * 1000, 2),
                        "payload": payload,
                        "allow_error": spec.get("allow_error", False),
                    }
                )
            except httpx.RequestError as exc:
                results.append(
                    {
                        "name": spec["name"],
                        "status": None,
                        "elapsed_ms": round((time.perf_counter() - start) * 1000, 2),
                        "error": str(exc),
                        "allow_error": spec.get("allow_error", False),
                    }
                )

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe the FastAPI debugging service.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Service base URL")
    parser.add_argument("--include-crash", action="store_true", help="Also hit the known crashing endpoint")
    parser.add_argument("--api-key", help="Optional API key to send as x-api-key header")
    parser.add_argument("--container", help="Tail docker logs for this container name")
    args = parser.parse_args()

    api_key = args.api_key or os.getenv("FASTAPI_DEBUG_API_KEY")

    print(f"Using base URL: {args.base_url}")
    if api_key:
        print("Sending x-api-key header from CLI argument or env var.")

    results = run_checks(args.base_url, include_crash=args.include_crash, api_key=api_key)

    print("\n=== Endpoint Report ===")
    selected = [t for t in TESTS if args.include_crash or t["name"] != "crash"]
    for spec, info in zip(selected, results):
        status = info.get("status", "ERROR")
        elapsed = info.get("elapsed_ms")
        print(f"[{spec['name']}] {spec['path']} -> {status} in {elapsed} ms")
        if "error" in info:
            print(f"  error: {info['error']}")
        else:
            print(f"  payload preview: {format_payload(info['payload'])}")
        if spec.get("allow_error"):
            print("  (failure expected for this smoke test)")
        print("-" * 50)

    failures = [r for r in results if (r.get("status") not in (200, 201, 202) and not r.get("allow_error")) or "error" in r]

    if args.container:
        print("\n=== Container Logs (tail) ===")
        print(tail_logs(args.container))

    if failures:
        print("\nPossible issues detected:")
        for failure in failures:
            if "error" in failure:
                print(f" - {failure['name']}: request error -> {failure['error']}")
            else:
                print(f" - {failure['name']}: unexpected status {failure['status']}")
        print("\nUse these signals to guide deeper debugging (docker logs, exec, etc.).")
        return 1

    print("\nAll endpoints responded as expected for this smoke test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
