from fastapi import APIRouter

from app.api.calls import router as calls_router
from app.api.analysis import router as analysis_router
from app.api.failures import router as failures_router
from app.api.tests import router as tests_router
from app.api.evaluations import router as evaluations_router

from app.api.overview import router as overview_router
from app.api.agent_versions import router as agent_versions_router
from app.api.digital_twins import router as digital_twins_router
from app.api.pipeline_runs import router as pipeline_runs_router
from app.api.review_queue import router as review_queue_router

api_router = APIRouter()

api_router.include_router(calls_router)
api_router.include_router(analysis_router)
api_router.include_router(failures_router)
api_router.include_router(tests_router)
api_router.include_router(evaluations_router)
api_router.include_router(overview_router)
api_router.include_router(agent_versions_router)
api_router.include_router(digital_twins_router)
api_router.include_router(pipeline_runs_router)
api_router.include_router(review_queue_router)

__all__ = ["api_router"]
