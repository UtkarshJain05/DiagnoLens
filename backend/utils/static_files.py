import os

from fastapi import FastAPI
from fastapi.responses import FileResponse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIST = os.path.realpath(os.path.join(BASE_DIR, "..", "frontend"))
_INDEX_HTML = os.path.join(FRONTEND_DIST, "index.html")
_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".svg", ".webp", ".ico"})


def mount_static_frontend(app: FastAPI) -> None:
    """Serve the built-in Vanilla JS frontend from the same FastAPI origin."""
    if not os.path.exists(FRONTEND_DIST):
        print(f"Warning: Frontend directory not found at {FRONTEND_DIST}.")
        return

    @app.get("/{rest_of_path:path}", include_in_schema=False)
    async def serve_frontend(rest_of_path: str):
        if rest_of_path:
            candidate = os.path.realpath(os.path.join(FRONTEND_DIST, rest_of_path))
            if candidate.startswith(FRONTEND_DIST + os.sep) and os.path.isfile(candidate):
                ext = os.path.splitext(candidate)[1].lower()
                cache_header = "public, max-age=86400" if ext in _IMAGE_EXTS else "no-cache"
                return FileResponse(candidate, headers={"Cache-Control": cache_header})
        return FileResponse(_INDEX_HTML, headers={"Cache-Control": "no-cache"})
