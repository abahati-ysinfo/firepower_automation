"""Deploy and verify API endpoints."""

from fastapi import APIRouter, HTTPException

from app.core import session_manager
from app.core.fdm_client import FDMClientError
from app.services.deploy_service import deploy, check_pending_changes
from app.services.verify_service import run_verification
from app.services import discovery_service

router = APIRouter(tags=["deploy"])


@router.post("/deploy/start")
async def start_deploy() -> dict:
    """Trigger FDM deployment."""
    try:
        client = session_manager.get_client()
    except RuntimeError as exc:
        raise HTTPException(401, str(exc)) from exc

    result = await deploy(client)
    return result.model_dump()


@router.get("/deploy/pending")
async def get_pending_changes() -> dict:
    """Check for pending changes before deploy."""
    try:
        client = session_manager.get_client()
    except RuntimeError as exc:
        raise HTTPException(401, str(exc)) from exc

    return await check_pending_changes(client)


@router.post("/verify/run")
async def run_verify() -> dict:
    """Run read-only API verification of deployed config."""
    try:
        client = session_manager.get_client()
    except RuntimeError as exc:
        raise HTTPException(401, str(exc)) from exc

    obj_map = discovery_service.get_cached_object_map()
    vr_id = obj_map.virtual_router_id if obj_map else None

    return await run_verification(client, vr_id)


@router.get("/verify/cli-commands")
async def get_cli_commands() -> dict:
    """Return suggested CLI commands for manual verification."""
    from app.services.verify_service import CLI_COMMANDS
    return {"commands": CLI_COMMANDS}
