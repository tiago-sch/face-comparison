FROM python:3.11-slim

# dlib build deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake libopenblas-dev liblapack-dev libx11-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

ENV FACE_DISTANCE_THRESHOLD=0.5
EXPOSE 8001

# SEC-F09 (Epic 63) — drop privileges. This sidecar receives user-supplied image
# bytes and hands them to dlib, so it is exactly the process that should not be
# root. python:3.11-slim has no unprivileged user of its own; create one.
RUN useradd --system --uid 1001 --create-home appuser && chown -R appuser:appuser /app
USER appuser

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
