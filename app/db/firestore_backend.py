"""Firestore backend — free-tier cloud metadata store (Render-friendly)."""
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

from google.cloud import firestore
from google.oauth2 import service_account

from app.config import (
    FIREBASE_CREDENTIALS_FILE,
    FIREBASE_CREDENTIALS_JSON,
    FIREBASE_PROJECT_ID,
)
from app.db.base import DatabaseBackend
from app.db.models import EventRecord, PhotoRecord
from app.schemas import EventCreate, PhotoRegister

EVENTS_COLLECTION = "events"
PHOTOS_COLLECTION = "photos"


def _stable_int_id(key: str) -> int:
    """Deterministic int id for API compatibility across backends."""
    digest = hashlib.sha256(key.encode()).hexdigest()
    return int(digest[:8], 16) % (2**31 - 1)


def _parse_datetime(value) -> datetime:
    if isinstance(value, datetime):
        return value.replace(tzinfo=None) if value.tzinfo else value
    if hasattr(value, "timestamp"):
        return datetime.utcfromtimestamp(value.timestamp())
    return datetime.utcnow()


def _load_service_account_info() -> dict:
    """Load Firebase credentials from file or env (never multi-line .env JSON)."""
    if FIREBASE_CREDENTIALS_FILE:
        path = Path(FIREBASE_CREDENTIALS_FILE)
        if not path.is_file():
            raise FileNotFoundError(
                f"FIREBASE_CREDENTIALS_FILE not found: {path.resolve()}"
            )
        return json.loads(path.read_text())

    if FIREBASE_CREDENTIALS_JSON:
        raw = FIREBASE_CREDENTIALS_JSON.strip()
        if raw == "{" or not raw.startswith("{"):
            raise ValueError(
                "FIREBASE_CREDENTIALS_JSON is invalid. "
                "Use FIREBASE_CREDENTIALS_FILE=./your-key.json for local dev, "
                "or paste the full JSON as a single line for Render."
            )
        return json.loads(raw)

    gac = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
    if gac and Path(gac).is_file():
        return json.loads(Path(gac).read_text())

    raise ValueError(
        "Firestore credentials missing. Set one of: "
        "FIREBASE_CREDENTIALS_FILE (local), "
        "FIREBASE_CREDENTIALS_JSON (Render, single line), "
        "or GOOGLE_APPLICATION_CREDENTIALS."
    )


def _create_firestore_client() -> firestore.Client:
    info = _load_service_account_info()
    credentials = service_account.Credentials.from_service_account_info(info)
    project = FIREBASE_PROJECT_ID or info.get("project_id")
    return firestore.Client(project=project, credentials=credentials)


class FirestoreBackend(DatabaseBackend):
    def __init__(self) -> None:
        self._db = _create_firestore_client()

    def init(self) -> None:
        # Firestore is schemaless — no migration step required.
        pass

    def _event_doc(self, slug: str):
        return self._db.collection(EVENTS_COLLECTION).document(slug)

    def _photo_doc(self, event_slug: str, photo_id: str):
        doc_id = f"{event_slug}__{photo_id}"
        return self._db.collection(PHOTOS_COLLECTION).document(doc_id)

    def create_event(self, payload: EventCreate, slug: str) -> EventRecord:
        now = datetime.utcnow()
        numeric_id = _stable_int_id(f"event:{slug}")
        data = {
            "slug": slug,
            "name": payload.name,
            "description": payload.description,
            "created_at": now,
            "numeric_id": numeric_id,
        }
        self._event_doc(slug).set(data)
        return EventRecord(
            id=numeric_id,
            slug=slug,
            name=payload.name,
            description=payload.description,
            created_at=now,
            photo_count=0,
        )

    def list_events(self) -> list[EventRecord]:
        docs = self._db.collection(EVENTS_COLLECTION).stream()
        events: list[EventRecord] = []
        for doc in docs:
            data = doc.to_dict()
            slug = data["slug"]
            events.append(
                EventRecord(
                    id=data.get("numeric_id", _stable_int_id(f"event:{slug}")),
                    slug=slug,
                    name=data["name"],
                    description=data.get("description", ""),
                    created_at=_parse_datetime(data.get("created_at")),
                    photo_count=self._count_photos_for_event(slug),
                )
            )
        events.sort(key=lambda e: e.created_at, reverse=True)
        return events

    def _count_photos_for_event(self, event_slug: str) -> int:
        query = (
            self._db.collection(PHOTOS_COLLECTION)
            .where("event_slug", "==", event_slug)
        )
        return sum(1 for _ in query.stream())

    def get_event_by_slug(self, slug: str) -> EventRecord | None:
        doc = self._event_doc(slug).get()
        if not doc.exists:
            return None
        data = doc.to_dict()
        return EventRecord(
            id=data.get("numeric_id", _stable_int_id(f"event:{slug}")),
            slug=slug,
            name=data["name"],
            description=data.get("description", ""),
            created_at=_parse_datetime(data.get("created_at")),
            photo_count=self._count_photos_for_event(slug),
        )

    def delete_event(self, slug: str) -> bool:
        event_ref = self._event_doc(slug)
        if not event_ref.get().exists:
            return False

        batch = self._db.batch()
        photos = (
            self._db.collection(PHOTOS_COLLECTION)
            .where("event_slug", "==", slug)
            .stream()
        )
        for photo in photos:
            batch.delete(photo.reference)
        batch.delete(event_ref)
        batch.commit()
        return True

    def register_photo(self, slug: str, payload: PhotoRegister) -> PhotoRecord | None:
        if not self._event_doc(slug).get().exists:
            return None

        event_id = _stable_int_id(f"event:{slug}")
        doc_ref = self._photo_doc(slug, payload.photo_id)
        existing = doc_ref.get()
        now = datetime.utcnow()
        numeric_id = _stable_int_id(f"photo:{slug}:{payload.photo_id}")

        data = {
            "event_slug": slug,
            "event_id": event_id,
            "photo_id": payload.photo_id,
            "original_name": payload.original_name,
            "thumb_url": payload.thumb_url,
            "full_url": payload.full_url,
            "face_count": payload.face_count,
            "numeric_id": numeric_id,
            "created_at": now,
        }

        if existing.exists:
            prev = existing.to_dict()
            data["created_at"] = prev.get("created_at", now)
            doc_ref.set(data, merge=True)
        else:
            doc_ref.set(data)

        saved = doc_ref.get().to_dict()
        return PhotoRecord(
            id=saved.get("numeric_id", numeric_id),
            event_id=event_id,
            photo_id=payload.photo_id,
            original_name=payload.original_name,
            thumb_url=payload.thumb_url,
            full_url=payload.full_url,
            face_count=payload.face_count,
            created_at=_parse_datetime(saved.get("created_at", now)),
        )

    def list_photos(self, slug: str) -> list[PhotoRecord] | None:
        if not self._event_doc(slug).get().exists:
            return None

        event_id = _stable_int_id(f"event:{slug}")
        query = (
            self._db.collection(PHOTOS_COLLECTION)
            .where("event_slug", "==", slug)
        )
        photos = []
        for doc in query.stream():
            data = doc.to_dict()
            photos.append(
                PhotoRecord(
                    id=data.get(
                        "numeric_id",
                        _stable_int_id(f"photo:{slug}:{data['photo_id']}"),
                    ),
                    event_id=event_id,
                    photo_id=data["photo_id"],
                    original_name=data["original_name"],
                    thumb_url=data.get("thumb_url"),
                    full_url=data.get("full_url"),
                    face_count=data.get("face_count", 0),
                    created_at=_parse_datetime(data.get("created_at")),
                )
            )
        photos.sort(key=lambda p: p.created_at, reverse=True)
        return photos

    def count_photos(self, event_id: int) -> int:
        # Firestore uses slug as the primary key; count by scanning event docs.
        for doc in self._db.collection(EVENTS_COLLECTION).stream():
            data = doc.to_dict()
            nid = data.get("numeric_id", _stable_int_id(f"event:{data['slug']}"))
            if nid == event_id:
                return self._count_photos_for_event(data["slug"])
        return 0
