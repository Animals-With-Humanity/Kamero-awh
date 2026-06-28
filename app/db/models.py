"""Domain models — backend-agnostic records returned by all database adapters."""
from dataclasses import dataclass
from datetime import datetime


@dataclass
class EventRecord:
    id: int
    slug: str
    name: str
    description: str
    created_at: datetime
    photo_count: int = 0


@dataclass
class PhotoRecord:
    id: int
    event_id: int
    photo_id: str
    original_name: str
    thumb_url: str | None
    full_url: str | None
    face_count: int
    created_at: datetime
