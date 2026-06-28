import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.db.factory import init_db
from app.routers import admin, guest
from app.config import FACE_DEVICE, DATABASE_BACKEND

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("kamero")

app = FastAPI(title="Kamero — Cloud Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin.router)
app.include_router(guest.router)


@app.on_event("startup")
def on_startup():
    init_db()
    logger.info(
        "Kamero cloud server started. Face device: %s, database: %s",
        FACE_DEVICE,
        DATABASE_BACKEND,
    )


@app.get("/api/health")
def health():
    return {"status": "ok", "face_device": FACE_DEVICE, "database": DATABASE_BACKEND}


# --- Frontend routes ---

@app.get("/guest/{slug}")
def guest_page(slug: str):
    return FileResponse(FRONTEND_DIR / "guest" / "index.html")


@app.get("/admin")
def admin_page():
    return FileResponse(FRONTEND_DIR / "admin" / "index.html")


@app.get("/admin/event.html")
def admin_event_page():
    return FileResponse(FRONTEND_DIR / "admin" / "event.html")


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    logger.warning("Frontend dist/ not found — API-only mode")
