"""
Cloud server configuration.
All values come from environment variables (set in Fly.io / Railway / your VPS).
"""
import os
from dotenv import load_dotenv
load_dotenv()
# ---------------------------------------------------------------------------
# Qdrant (same cluster the local processor writes to)
# ---------------------------------------------------------------------------
QDRANT_URL = os.environ["QDRANT_URL"]           # required
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")

# ---------------------------------------------------------------------------
# Face engine (selfie-side only — single face, fast on CPU)
# ---------------------------------------------------------------------------
# On the cloud server this almost always stays "cpu".
# A single selfie embedding takes <200 ms on a cheap VPS.
FACE_DEVICE = os.getenv("FACE_DEVICE", "cpu").lower()
MATCH_THRESHOLD = float(os.getenv("MATCH_THRESHOLD", "0.35"))
MAX_MATCHES = int(os.getenv("MAX_MATCHES", "500"))

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]   # required — no default
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-prod")

# ---------------------------------------------------------------------------
# Database (event + photo metadata; Qdrant holds the vectors)
# DATABASE_BACKEND: sqlite | firestore | postgres
# ---------------------------------------------------------------------------
DATABASE_BACKEND = os.getenv("DATABASE_BACKEND", "sqlite")
DB_PATH = os.getenv("DB_PATH", "/data/kamero.db")
DATABASE_URL = os.getenv("DATABASE_URL", "")  # required when DATABASE_BACKEND=postgres

# Firestore (required when DATABASE_BACKEND=firestore)
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")
# Local dev: path to downloaded service-account JSON file
FIREBASE_CREDENTIALS_FILE = os.getenv("FIREBASE_CREDENTIALS_FILE", "")
# Render/production: paste full JSON as ONE line (no line breaks)
FIREBASE_CREDENTIALS_JSON = os.getenv("FIREBASE_CREDENTIALS_JSON", "")

# ---------------------------------------------------------------------------
# Object storage (read-only on the cloud server — URLs come from Qdrant payloads)
# Images are served directly from S3/R2 to the browser.
# The server only needs the public base URL to construct guest links.
# ---------------------------------------------------------------------------
S3_PUBLIC_BASE_URL = os.getenv("S3_PUBLIC_BASE_URL", "")

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", f"http://localhost:{PORT}")

# ---------------------------------------------------------------------------
# Upload limits (selfies from guests — keep small)
# ---------------------------------------------------------------------------
MAX_SELFIE_MB = int(os.getenv("MAX_SELFIE_MB", "10"))
ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
