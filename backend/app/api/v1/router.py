from fastapi import APIRouter

from app.api.v1.endpoints.assessment import router as assessment_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.consent import router as consent_router
from app.api.v1.endpoints.profile import router as profile_router
from app.api.v1.endpoints.emotion_results import router as emotion_results_router


api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(profile_router)
api_router.include_router(consent_router)
api_router.include_router(assessment_router)
api_router.include_router(emotion_results_router)