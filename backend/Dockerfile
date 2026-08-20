# syntax=docker/dockerfile:1

# =============================================================================
# Base: shared system dependencies (WeasyPrint needs Pango/Cairo/GDK-Pixbuf).
# =============================================================================
FROM python:3.12-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
        libpango-1.0-0 \
        libpangocairo-1.0-0 \
        libgdk-pixbuf-2.0-0 \
        libcairo2 \
        libffi-dev \
        shared-mime-info \
        fonts-liberation \
        curl \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# =============================================================================
# Dependencies stage — cached separately from source so code edits don't
# invalidate the (slow) native-dependency install layer.
# =============================================================================
FROM base AS dependencies

COPY requirements.txt requirements-dev.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

# =============================================================================
# Development target — includes dev/test tooling, source mounted via volume.
# =============================================================================
FROM dependencies AS development

RUN pip install -r requirements-dev.txt
COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# =============================================================================
# Production target — minimal image, no dev tooling, runs as non-root user.
# =============================================================================
FROM dependencies AS production

RUN useradd --create-home --uid 1000 appuser
COPY --chown=appuser:appuser . .
RUN mkdir -p /app/storage && chown -R appuser:appuser /app/storage

USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
