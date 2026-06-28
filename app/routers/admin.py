"""
Admin API — event management and photo registration.
All endpoints require the X-Admin-Password header.

The local processor calls /api/admin/events/{slug}/register-photo
after processing each photo, to create the metadata record.
"""
import re
import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException, Header

from app.config import ADMIN_PASSWORD, PUBLIC_BASE_URL
from app.db.base import DatabaseBackend
from app.db.factory import get_db
from app.schemas import EventCreate, EventOut, PhotoRegister, PhotoOut

logger = logging.getLogger("kamero.admin")
router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(x_admin_password: str = Header(default="")):
    if x_admin_password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid admin password")


def slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
    return f"{base}-{uuid.uuid4().hex[:6]}"


def _event_out(record) -> EventOut:
    return EventOut(
        id=record.id,
        slug=record.slug,
        name=record.name,
        description=record.description,
        created_at=record.created_at,
        photo_count=record.photo_count,
    )


def _photo_out(record) -> PhotoOut:
    return PhotoOut(
        id=record.id,
        photo_id=record.photo_id,
        original_name=record.original_name,
        thumb_url=record.thumb_url,
        full_url=record.full_url,
        face_count=record.face_count,
        created_at=record.created_at,
    )


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

@router.post("/events", response_model=EventOut, dependencies=[Depends(require_admin)])
def create_event(payload: EventCreate, db: DatabaseBackend = Depends(get_db)):
    slug = slugify(payload.name)
    return _event_out(db.create_event(payload, slug))


@router.get("/events", response_model=list[EventOut], dependencies=[Depends(require_admin)])
def list_events(db: DatabaseBackend = Depends(get_db)):
    return [_event_out(e) for e in db.list_events()]


@router.get("/events/{slug}", response_model=EventOut, dependencies=[Depends(require_admin)])
def get_event(slug: str, db: DatabaseBackend = Depends(get_db)):
    event = db.get_event_by_slug(slug)
    if not event:
        raise HTTPException(404, "Event not found")
    return _event_out(event)


@router.delete("/events/{slug}", dependencies=[Depends(require_admin)])
def delete_event(slug: str, db: DatabaseBackend = Depends(get_db)):
    if not db.delete_event(slug):
        raise HTTPException(404, "Event not found")
    return {"ok": True, "note": "Run delete_event_vectors(slug) in the local processor to clean Qdrant"}


# ---------------------------------------------------------------------------
# Photo registration (called by local processor after processing)
# ---------------------------------------------------------------------------

@router.post("/events/{slug}/register-photo",
             response_model=PhotoOut,
             dependencies=[Depends(require_admin)])
def register_photo(slug: str, payload: PhotoRegister, db: DatabaseBackend = Depends(get_db)):
    """
    Called by the local processor to create a Photo metadata record.
    Idempotent: if photo_id already exists for this event, update it.
    """
    photo = db.register_photo(slug, payload)
    if photo is None:
        raise HTTPException(404, "Event not found")
    return _photo_out(photo)


@router.get("/events/{slug}/photos",
            response_model=list[PhotoOut],
            dependencies=[Depends(require_admin)])
def list_photos(slug: str, db: DatabaseBackend = Depends(get_db)):
    photos = db.list_photos(slug)
    if photos is None:
        raise HTTPException(404, "Event not found")
    return [_photo_out(p) for p in photos]


@router.get("/events/{slug}/guest-link", dependencies=[Depends(require_admin)])
def guest_link(slug: str, db: DatabaseBackend = Depends(get_db)):
    event = db.get_event_by_slug(slug)
    if not event:
        raise HTTPException(404, "Event not found")
    return {"url": f"{PUBLIC_BASE_URL}/guest/{slug}"}
