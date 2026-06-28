"""
Database layer — pluggable backends via DATABASE_BACKEND env var.
Supports: sqlite (default), firestore, postgres.
"""
from app.db import get_db, init_db
from app.db.models import EventRecord, PhotoRecord

__all__ = ["get_db", "init_db", "EventRecord", "PhotoRecord"]
