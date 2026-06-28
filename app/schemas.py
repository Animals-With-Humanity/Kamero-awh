from datetime import datetime
from pydantic import BaseModel


class EventCreate(BaseModel):
    name: str
    description: str = ""


class EventOut(BaseModel):
    id: int
    slug: str
    name: str
    description: str
    created_at: datetime
    photo_count: int = 0

    class Config:
        from_attributes = True


class PhotoRegister(BaseModel):
    """Payload sent by the local processor to register a processed photo."""
    photo_id: str          # stable UUID (same as Qdrant payload photo_id)
    original_name: str
    thumb_url: str
    full_url: str
    face_count: int = 0


class PhotoOut(BaseModel):
    id: int
    photo_id: str
    original_name: str
    thumb_url: str | None
    full_url: str | None
    face_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class MatchResult(BaseModel):
    photo_id: str
    thumb_url: str
    full_url: str
    original_name: str
    similarity: float


class MatchResponse(BaseModel):
    status: str            # "ok" | "no_face_found" | "multiple_faces_used_largest"
    matches: list[MatchResult]
    faces_in_selfie: int = 0
    total_matches: int = 0
