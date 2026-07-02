"""Top-level API router — mounts all sub-routers."""

from fastapi import APIRouter

from app.api.sessions import router as sessions_router
from app.api.discovery import router as discovery_router
from app.api.phases import router as phases_router
from app.api.workbench import router as workbench_router
from app.api.deploy import router as deploy_router
from app.api.config import router as config_router
from app.api.logs import router as logs_router

api_router = APIRouter(prefix="/api")

api_router.include_router(sessions_router)
api_router.include_router(discovery_router)
api_router.include_router(phases_router)
api_router.include_router(workbench_router)
api_router.include_router(deploy_router)
api_router.include_router(config_router)
api_router.include_router(logs_router)
