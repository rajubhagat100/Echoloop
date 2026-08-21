from fastapi import APIRouter

from app.api.calls import router as calls_router
from app.api.analysis import router as analysis_router
from app.api.failures import router as failures_router
from app.api.tests import router as tests_router
from app.api.evaluations import router as evaluations_router

api_router = APIRouter()

api_router.include_router(calls_router)
api_router.include_router(analysis_router)
api_router.include_router(failures_router)
api_router.include_router(tests_router)
api_router.include_router(evaluations_router)

__all__ = ["api_router"]
