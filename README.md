# face-comparison

A lightweight FastAPI microservice that compares a liveness-challenge frame against a profile photo using [face_recognition](https://github.com/ageitgey/face_recognition).

## Endpoints

### `POST /compare`

Compare a base64-encoded JPEG frame against a photo URL.

**Request**
```json
{
  "frame_b64": "<base64-encoded JPEG>",
  "photo_url": "https://cdn.example.com/profile.jpg"
}
```

**Response**
```json
{
  "match": true,
  "distance": 0.38
}
```

- `match` — `true` if the faces are considered the same person
- `distance` — lower is more similar; threshold is configurable via `FACE_DISTANCE_THRESHOLD`

### `GET /health`

Returns `{"status": "ok"}`.

## Configuration

| Env var                  | Default | Description                                      |
|--------------------------|---------|--------------------------------------------------|
| `FACE_DISTANCE_THRESHOLD`| `0.5`   | Maximum face distance to consider a match        |

## Running locally

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

## Docker

```bash
docker build -t face-comparison .
docker run -p 8001:8001 face-comparison
```

> **Note:** The first build takes ~10 minutes because `dlib` is compiled from source. Subsequent builds use the cached layer.

## Requirements

- Python 3.11
- See `requirements.txt` for Python dependencies
- Build deps (handled in Dockerfile): `cmake`, `build-essential`, `libopenblas-dev`, `liblapack-dev`
