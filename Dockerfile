FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080 \
    HOME=/home/appuser

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 appuser

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN python -m pip install --upgrade pip \
    && python -m pip install --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple torch \
    && python -m pip install -r requirements.txt

COPY --chown=1000:1000 backend/app.py ./backend/app.py
COPY --chown=1000:1000 frontend/ ./frontend/
COPY --chown=1000:1000 models/code_search.index models/snippets_metadata.pkl ./models/
COPY --chown=1000:1000 THIRD_PARTY_NOTICES.md ./THIRD_PARTY_NOTICES.md
COPY --chown=1000:1000 licenses/ ./licenses/

USER 1000:1000

EXPOSE 8080

CMD ["sh", "-c", "exec python -m uvicorn backend.app:app --host 0.0.0.0 --port $PORT"]


