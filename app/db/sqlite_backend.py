"""SQLite backend via SQLAlchemy (local dev + Fly.io with persistent volume)."""
from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    Column, DateTime, ForeignKey, Integer, String, Text, create_engine,
)
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

from app.config import DB_PATH
from app.db.base import DatabaseBackend
from app.db.models import EventRecord, PhotoRecord
from app.schemas import EventCreate, PhotoRegister

Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    photos = relationship("Photo", back_populates="event", cascade="all, delete-orphan")


class Photo(Base):
    __tablename__ = "photos"

    id = Column(Integer, primary_key=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    photo_id = Column(String, nullable=False, index=True)
    original_name = Column(String, nullable=False)
    thumb_url = Column(String, nullable=True)
    full_url = Column(String, nullable=True)
    face_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    event = relationship("Event", back_populates="photos")


def _event_to_record(event: Event, photo_count: int = 0) -> EventRecord:
    return EventRecord(
        id=event.id,
        slug=event.slug,
        name=event.name,
        description=event.description or "",
        created_at=event.created_at,
        photo_count=photo_count,
    )


def _photo_to_record(photo: Photo) -> PhotoRecord:
    return PhotoRecord(
        id=photo.id,
        event_id=photo.event_id,
        photo_id=photo.photo_id,
        original_name=photo.original_name,
        thumb_url=photo.thumb_url,
        full_url=photo.full_url,
        face_count=photo.face_count,
        created_at=photo.created_at,
    )


class SQLiteBackend(DatabaseBackend):
    def __init__(self) -> None:
        self._session_factory = SessionLocal

    def _session(self) -> Session:
        return self._session_factory()

    def init(self) -> None:
        Base.metadata.create_all(bind=engine)

    def create_event(self, payload: EventCreate, slug: str) -> EventRecord:
        with self._session() as db:
            event = Event(slug=slug, name=payload.name, description=payload.description)
            db.add(event)
            db.commit()
            db.refresh(event)
            return _event_to_record(event, photo_count=0)

    def list_events(self) -> list[EventRecord]:
        with self._session() as db:
            events = db.query(Event).order_by(Event.created_at.desc()).all()
            return [
                _event_to_record(
                    e,
                    photo_count=db.query(Photo).filter(Photo.event_id == e.id).count(),
                )
                for e in events
            ]

    def get_event_by_slug(self, slug: str) -> EventRecord | None:
        with self._session() as db:
            event = db.query(Event).filter(Event.slug == slug).first()
            if not event:
                return None
            count = db.query(Photo).filter(Photo.event_id == event.id).count()
            return _event_to_record(event, photo_count=count)

    def delete_event(self, slug: str) -> bool:
        with self._session() as db:
            event = db.query(Event).filter(Event.slug == slug).first()
            if not event:
                return False
            db.delete(event)
            db.commit()
            return True

    def register_photo(self, slug: str, payload: PhotoRegister) -> PhotoRecord | None:
        with self._session() as db:
            event = db.query(Event).filter(Event.slug == slug).first()
            if not event:
                return None

            existing = db.query(Photo).filter(
                Photo.event_id == event.id, Photo.photo_id == payload.photo_id
            ).first()

            if existing:
                existing.thumb_url = payload.thumb_url
                existing.full_url = payload.full_url
                existing.face_count = payload.face_count
                existing.original_name = payload.original_name
                db.commit()
                db.refresh(existing)
                return _photo_to_record(existing)

            photo = Photo(
                event_id=event.id,
                photo_id=payload.photo_id,
                original_name=payload.original_name,
                thumb_url=payload.thumb_url,
                full_url=payload.full_url,
                face_count=payload.face_count,
            )
            db.add(photo)
            db.commit()
            db.refresh(photo)
            return _photo_to_record(photo)

    def list_photos(self, slug: str) -> list[PhotoRecord] | None:
        with self._session() as db:
            event = db.query(Event).filter(Event.slug == slug).first()
            if not event:
                return None
            photos = (
                db.query(Photo)
                .filter(Photo.event_id == event.id)
                .order_by(Photo.created_at.desc())
                .all()
            )
            return [_photo_to_record(p) for p in photos]

    def count_photos(self, event_id: int) -> int:
        with self._session() as db:
            return db.query(Photo).filter(Photo.event_id == event_id).count()
