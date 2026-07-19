import base64
import io
import logging
import os
import urllib.parse

import face_recognition
import numpy as np
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="CasTyou face-comparison sidecar")

DISTANCE_THRESHOLD = float(os.getenv("FACE_DISTANCE_THRESHOLD", "0.5"))


class CompareRequest(BaseModel):
    frame_b64: str      # base64-encoded JPEG captured by the liveness challenge
    photo_url: str      # user's profile photo: CDN URL or inline data: URI


class CompareResponse(BaseModel):
    match: bool
    distance: float


def decode_frame(frame_b64: str) -> np.ndarray:
    """Decode a base64 JPEG string to a face_recognition-compatible numpy array."""
    data = base64.b64decode(frame_b64)
    image = Image.open(io.BytesIO(data)).convert("RGB")
    return face_recognition.load_image_file(io.BytesIO(data))


def fetch_photo(photo_url: str) -> np.ndarray:
    """Load the profile photo from a CDN URL or an inline data: URI.

    The profile photo may be stored as a `data:image/...;base64,...` URI rather
    than a remote URL, in which case there is nothing to fetch — decode it
    directly. `requests` has no adapter for the data: scheme and would raise.
    """
    if photo_url.startswith("data:"):
        header, _, encoded = photo_url.partition(",")
        if ";base64" in header:
            content = base64.b64decode(encoded)
        else:
            content = urllib.parse.unquote_to_bytes(encoded)
        return face_recognition.load_image_file(io.BytesIO(content))

    response = requests.get(photo_url, timeout=10)
    response.raise_for_status()
    return face_recognition.load_image_file(io.BytesIO(response.content))


@app.post("/compare", response_model=CompareResponse)
def compare(req: CompareRequest) -> JSONResponse:
    try:
        frame_image = decode_frame(req.frame_b64)
    except Exception as exc:
        logger.error("Failed to decode liveness frame: %s", exc)
        raise HTTPException(status_code=400, detail="Invalid frame image") from exc

    try:
        photo_image = fetch_photo(req.photo_url)
    except Exception as exc:
        logger.error("Failed to fetch profile photo from %s: %s", req.photo_url, exc)
        raise HTTPException(status_code=422, detail="Could not retrieve profile photo") from exc

    frame_encodings = face_recognition.face_encodings(frame_image)
    photo_encodings = face_recognition.face_encodings(photo_image)

    if not frame_encodings:
        return JSONResponse(content={"match": False, "distance": 1.0})
    if not photo_encodings:
        return JSONResponse(content={"match": False, "distance": 1.0})

    distance = float(face_recognition.face_distance([photo_encodings[0]], frame_encodings[0])[0])
    match = distance <= DISTANCE_THRESHOLD

    logger.info("Face comparison result: match=%s distance=%.4f", match, distance)
    return JSONResponse(content={"match": match, "distance": distance})


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
