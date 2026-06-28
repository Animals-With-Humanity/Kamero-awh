"""
Selfie face embedding service — cloud server side.
Only used to embed the guest's selfie (one face, fast on CPU).
The heavy batch processing (event photos) runs only on the local machine.
"""
import logging
import numpy as np
import cv2

from app.config import FACE_DEVICE
# Re-use same constants
FACE_MODEL_NAME = "buffalo_l"
DETECTOR_SIZE = (640, 640)

logger = logging.getLogger("kamero.face")
_face_app = None


def _providers():
    if FACE_DEVICE == "cuda":
        return ["CUDAExecutionProvider", "CPUExecutionProvider"]
    return ["CPUExecutionProvider"]


def get_face_app():
    global _face_app
    if _face_app is None:
        from insightface.app import FaceAnalysis
        logger.info(f"Loading InsightFace model '{FACE_MODEL_NAME}' on {_providers()}")
        _face_app = FaceAnalysis(name=FACE_MODEL_NAME, providers=_providers())
        ctx_id = 0 if FACE_DEVICE == "cuda" else -1
        _face_app.prepare(ctx_id=ctx_id, det_size=DETECTOR_SIZE)
        logger.info("InsightFace ready.")
    return _face_app


def embed_selfie(image_bytes: bytes) -> tuple[np.ndarray | None, int]:
    """
    Detect faces in a selfie and return the embedding of the largest face.

    Returns:
        (embedding, num_faces_detected)
        embedding is None if no face was found.
    """
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return None, 0

    app = get_face_app()
    faces = app.get(img)
    if not faces:
        return None, 0

    # Use the largest face (most likely the selfie subject)
    faces.sort(key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]), reverse=True)
    return faces[0].normed_embedding.astype(np.float32), len(faces)
