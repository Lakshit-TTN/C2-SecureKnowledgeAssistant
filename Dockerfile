FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    FASTEMBED_CACHE_PATH=/models

WORKDIR /srv

COPY requirements.lock.txt .
RUN pip install -r requirements.lock.txt

COPY app ./app
COPY data/sample_docs ./data/sample_docs

# Download the embedding and reranker models at build time so startup needs no internet.
RUN python -c "from app.retrieval import models; models.embed_query('warm up'); models.rerank_scores('q', ['p'])"

# Run as a non-root user; only the index and log folders are writable.
RUN useradd --create-home appuser \
    && mkdir -p /srv/data/index /srv/logs \
    && chown -R appuser /srv/data/index /srv/logs /models
USER appuser

EXPOSE 8000 8001
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
