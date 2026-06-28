"""Abstract database interface — all backends implement this contract."""
from abc import ABC, abstractmethod

from app.db.models import EventRecord, PhotoRecord
from app.schemas import EventCreate, PhotoRegister


class DatabaseBackend(ABC):
    """Common CRUD contract for event + photo metadata."""

    @abstractmethod
    def init(self) -> None:
        """Create tables/collections if they do not exist."""

    @abstractmethod
    def create_event(self, payload: EventCreate, slug: str) -> EventRecord:
        ...

    @abstractmethod
    def list_events(self) -> list[EventRecord]:
        ...

    @abstractmethod
    def get_event_by_slug(self, slug: str) -> EventRecord | None:
        ...

    @abstractmethod
    def delete_event(self, slug: str) -> bool:
        """Return True if deleted, False if not found."""

    @abstractmethod
    def register_photo(self, slug: str, payload: PhotoRegister) -> PhotoRecord | None:
        """Return PhotoRecord, or None if event not found."""

    @abstractmethod
    def list_photos(self, slug: str) -> list[PhotoRecord] | None:
        """Return photos, or None if event not found."""

    @abstractmethod
    def count_photos(self, event_id: int) -> int:
        ...
