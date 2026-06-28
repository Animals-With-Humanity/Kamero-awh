"""
Guest API — public endpoints for event guests.
No authentication required.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from app.config import MAX_SELFIE_MB, ALLOWED_IMAGE_EXT
from app.db.base import DatabaseBackend
from app.db.factory import get_db
from app.schemas import EventOut, MatchResponse
from app.services.face_engine import embed_selfie
from app.services.qdrant_search import search_faces

from pathlib import Path

logger = logging.getLogger("kamero.guest")
router = APIRouter(prefix="/api/guest", tags=["guest"])


@router.get("/events/{slug}", response_model=EventOut)
def get_event(slug: str, db: DatabaseBackend = Depends(get_db)):
    event = db.get_event_by_slug(slug)
    if not event:
        raise HTTPException(404, "Event not found")
    return EventOut(
        id=event.id,
        slug=event.slug,
        name=event.name,
        description=event.description,
        created_at=event.created_at,
        photo_count=event.photo_count,
    )


@router.post("/events/{slug}/find-me", response_model=MatchResponse)
async def find_me(slug: str, selfie: UploadFile = File(...), db: DatabaseBackend = Depends(get_db)):
    """
    Core guest endpoint.
    1. Accept selfie upload
    2. Embed the selfie face (InsightFace on the server — single face, fast)
    3. ANN search in Qdrant for this event
    4. Return matching photo URLs (served directly from S3/R2 to the browser)
    """
    event = db.get_event_by_slug(slug)
    if not event:
        raise HTTPException(404, "Event not found")

    ext = Path(selfie.filename or "").suffix.lower() or ".jpg"
    if ext not in ALLOWED_IMAGE_EXT:
        raise HTTPException(400, f"Unsupported file type: {ext}")

    content = await selfie.read()
    max_bytes = MAX_SELFIE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(413, f"Selfie too large (max {MAX_SELFIE_MB} MB)")

    embedding, num_faces = embed_selfie(content)
    if embedding is None:
        return MatchResponse(status="no_face_found", matches=[], faces_in_selfie=0)

    status = "ok" if num_faces == 1 else "multiple_faces_used_largest"
    matches = search_faces(slug, embedding)

    return MatchResponse(
        status=status,
        matches=matches,
        faces_in_selfie=num_faces,
        total_matches=len(matches),
    )
