import asyncio
import inspect
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .normalize import normalize_all
from .registry import get_platforms

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("allinone")

CACHE_SECONDS = 300
CACHE_LIMIT = 500

app = FastAPI(title="All in One")

# Websites on other domains that may call this API, comma separated. Set on Render, e.g.
# ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
origins = [o.strip().rstrip("/") for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET"])
pool = ThreadPoolExecutor(max_workers=16)
cache = {}    # key -> (saved at, products)
running = {}  # key -> future, so identical searches share one scrape


def _call(platform, query):
    """Runs in a worker thread, so slow scripts never freeze the server."""
    try:
        result = platform.search(query)
        if inspect.isawaitable(result):
            async def wait():
                return await result
            result = asyncio.run(wait())
        return normalize_all(result, platform.id)
    except SystemExit as exc:
        raise RuntimeError("the script called exit()") from exc


async def search_one(platform, query):
    started = time.monotonic()

    def answer(status, products=(), error=None):
        return {"platform": platform.id, "status": status, "count": len(products),
                "products": list(products), "error": error,
                "took_ms": int((time.monotonic() - started) * 1000)}

    if platform.error:
        return answer("error", error=platform.error)

    key = (platform.id, platform.version, query.casefold())
    saved = cache.get(key)
    if saved and time.monotonic() - saved[0] < CACHE_SECONDS:
        return answer("ok", saved[1])

    future = running.get(key)
    if future is None:
        future = asyncio.get_running_loop().run_in_executor(pool, _call, platform, query)
        running[key] = future

        def finished(done):
            running.pop(key, None)
            if not done.cancelled() and done.exception() is None and done.result():
                if len(cache) >= CACHE_LIMIT:
                    cache.pop(next(iter(cache)))
                cache[key] = (time.monotonic(), done.result())

        future.add_done_callback(finished)

    try:
        products = await asyncio.wait_for(asyncio.shield(future), platform.timeout)
    except asyncio.TimeoutError:
        return answer("error", error=f"{platform.name} took longer than {platform.timeout:g} seconds.")
    except Exception:
        log.exception("%s search failed", platform.name)
        return answer("error", error=f"{platform.name} could not be searched right now.")
    return answer("ok", products)


@app.get("/api/platforms")
def list_platforms():
    return [p.public() for p in get_platforms().values()]


@app.get("/api/search")
async def search(q: str = Query(..., min_length=1, max_length=100), platform: Optional[str] = None):
    query = " ".join(q.split())
    if not query or query.startswith("-"):
        raise HTTPException(422, "Type a product name to search.")
    platforms = get_platforms()
    if platform is not None:
        if platform not in platforms:
            raise HTTPException(404, "Unknown platform.")
        platforms = {platform: platforms[platform]}
    results = await asyncio.gather(*(search_one(p, query) for p in platforms.values()))
    return {"query": query, "results": results}


# Serve the built React app (frontend/dist) from the same server.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="site")
