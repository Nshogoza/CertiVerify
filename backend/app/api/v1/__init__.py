"""Aggregates all v1 routers under a single `api_router`.

Domain routers (auth, certificates, organizations, ...) register themselves
here as they're implemented; keeping this file as the single include point
means `app.main` never needs to change when a new router is added.
"""

from fastapi import APIRouter

from app.api.v1 import analytics, audit, auth, certificates, health, organizations, public, users

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(users.router)
api_router.include_router(organizations.router)
api_router.include_router(certificates.router)
api_router.include_router(public.router)
api_router.include_router(analytics.router)
api_router.include_router(audit.router)
