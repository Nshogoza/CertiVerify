"""Celery application instance.

Uses Redis as both broker and result backend (separate logical DBs from the
one used for caching/rate-limiting, see `.env.example`). Task modules are
registered via `include=` (not `autodiscover_tasks`, which only looks for a
`tasks.py` submodule per package — a Django convention that doesn't fit
`email_tasks.py`/`certificate_tasks.py`) and imported lazily by Celery after
this module finishes constructing `celery_app`, which avoids a circular
import (each task module does `from app.tasks.celery_app import celery_app`).
"""

from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "certiverify",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.email_tasks", "app.tasks.certificate_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=120,
    broker_connection_retry_on_startup=True,
)
