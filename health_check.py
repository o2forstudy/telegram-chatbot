"""Periodic HTTP reachability probe for the running Render service."""

import asyncio
import os
from contextlib import suppress

import httpx


INTERVAL_SECONDS = 14 * 60


async def health_check(url: str):
    """Probe the public service URL, not the authenticated webhook endpoint."""
    url = url.rstrip("/") + "/"

    async with httpx.AsyncClient(timeout=10) as client:
        while True:
            await asyncio.sleep(INTERVAL_SECONDS)
            try:
                response = await client.get(url)
                print(f"Self-check status: {response.status_code}", flush=True)
            except httpx.RequestError as exc:
                print(f"Self-check failed: {type(exc).__name__}", flush=True)


async def post_init(app):
    url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    if url:
        app.bot_data["health_task"] = asyncio.create_task(health_check(url))
        print("Periodic self-check enabled (every 14 minutes).", flush=True)


async def post_shutdown(app):
    task = app.bot_data.pop("health_task", None)
    if task is not None:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
