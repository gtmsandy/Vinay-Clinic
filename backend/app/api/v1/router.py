"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1 import audit, auth, doctor, health, patients, public, scheduling

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(public.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(patients.router)
api_v1_router.include_router(doctor.router)
api_v1_router.include_router(audit.router)
api_v1_router.include_router(scheduling.router)
