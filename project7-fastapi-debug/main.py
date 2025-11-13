import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Dict

import httpx
from fastapi import FastAPI, HTTPException

logging.basicConfig(level=logging.INFO)

inventory_cache: Dict[int, dict] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.info("Bootstrapping inventory cache")
    provider_url = os.getenv("INVENTORY_BOOTSTRAP", "https://inventory.example.com/bootstrap")
    fallback_inventory = [
        {"id": 1, "name": "widget", "price": 9.99, "quantity": 12},
        {"id": 2, "name": "gadget", "price": 14.5, "quantity": 7},
        {"id": 3, "name": "doodad", "price": 4.25, "quantity": 30},
    ]

    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            response = await client.get(provider_url)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list):
                raise ValueError("bootstrap payload must be a list")
    except (httpx.HTTPError, ValueError) as exc:
        logging.warning("Bootstrap from %s failed (%s). Using fallback inventory.", provider_url, exc)
        payload = fallback_inventory

    inventory_cache.update({item.get("id", idx): item for idx, item in enumerate(payload, start=1)})
    logging.info("Cache warm and ready with %d items", len(inventory_cache))
    yield


app = FastAPI(title="Inventory Service", version="0.3.0", lifespan=lifespan)


@app.get("/")
async def root() -> dict:
    return {
        "status": "starting",
        "version": os.getenv("RELEASE", "unknown"),
        "items_in_cache": len(inventory_cache),
    }


@app.get("/items/{item_id}")
async def fetch_item(item_id: int) -> dict:
    # prefer cached version first
    cached = inventory_cache.get(item_id)
    if cached:
        return cached

    api_key = os.getenv("API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Missing API_KEY secret")

    async with httpx.AsyncClient(timeout=2.0) as client:
        resp = await client.get("https://inventory.example.com/items/{item_id}", headers={"x-api-key": api_key})
        if resp.status_code >= 500:
            raise HTTPException(status_code=502, detail="Upstream inventory service unavailable")
    item = resp.json()
    inventory_cache[item_id] = item
    return item


@app.get("/slow")
async def slow_endpoint() -> dict:
    time.sleep(6)  # intentionally blocking, investigate!
    return {"message": "finally done"}


@app.get("/crash")
async def crash_endpoint() -> dict:
    return {"result": 1 / 0}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=False)
