"""
Qdrant search service — cloud server side.
Performs ANN search given a selfie embedding and returns matching photos.
"""
import logging
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

from app.config import QDRANT_URL, QDRANT_API_KEY, MATCH_THRESHOLD, MAX_MATCHES
from app.schemas import MatchResult

# Same collection name as local processor
QDRANT_COLLECTION = "kamero_faces"

logger = logging.getLogger("kamero.qdrant")
_client = None


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        kwargs = {"url": QDRANT_URL}
        if QDRANT_API_KEY:
            kwargs["api_key"] = QDRANT_API_KEY
        _client = QdrantClient(**kwargs)
    return _client


def search_faces(event_slug: str, query_embedding: np.ndarray) -> list[MatchResult]:
    """
    ANN search in Qdrant for the given embedding, filtered to one event.
    Returns deduplicated list of MatchResult (best match per unique photo_id).
    """
    client = get_client()

    # Search up to 5× MAX_MATCHES raw results to handle multiple faces per photo
    raw = client.search(
        collection_name=QDRANT_COLLECTION,
        query_vector=query_embedding.tolist(),
        query_filter=Filter(
            must=[FieldCondition(key="event_slug", match=MatchValue(value=event_slug))]
        ),
        limit=MAX_MATCHES * 5,
        score_threshold=MATCH_THRESHOLD,
        with_payload=True,
    )

    # De-duplicate: keep best similarity score per photo_id
    best: dict[str, dict] = {}
    for hit in raw:
        pid = hit.payload["photo_id"]
        if pid not in best or hit.score > best[pid]["score"]:
            best[pid] = {"score": hit.score, "payload": hit.payload}

    results = [
        MatchResult(
            photo_id=v["payload"]["photo_id"],
            thumb_url=v["payload"]["thumb_url"],
            full_url=v["payload"]["full_url"],
            original_name=v["payload"].get("original_name", "photo.jpg"),
            similarity=round(v["score"], 4),
        )
        for v in best.values()
    ]
    results.sort(key=lambda r: r.similarity, reverse=True)
    return results[:MAX_MATCHES]
