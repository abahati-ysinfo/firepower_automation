"""Discovery and preflight API endpoints."""

from fastapi import APIRouter, HTTPException

from app.core import session_manager
from app.core.fdm_client import FDMClientError
from app.services import discovery_service
from app.services.preflight_service import run_preflight
from app.models.deploy import PreflightResult

router = APIRouter(tags=["discovery"])


@router.post("/discovery/run")
async def run_discovery() -> dict:
    """Run full read-only discovery against the connected firewall."""
    try:
        client = session_manager.get_client()
    except RuntimeError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    try:
        result = await discovery_service.run_discovery(client)
        return result.model_dump()
    except FDMClientError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": str(exc),
                "method": exc.method,
                "url": exc.url,
                "status_code": exc.status_code,
                "suggestion": "Check firewall connectivity and session status.",
            },
        ) from exc


@router.get("/discovery/objects/{object_type}")
async def get_discovery_objects(object_type: str) -> dict:
    """Get cached discovery data by type."""
    obj_map = discovery_service.get_cached_object_map()
    if obj_map is None:
        raise HTTPException(
            status_code=404,
            detail="No discovery data available. Run discovery first.",
        )

    type_map = {
        "interfaces": obj_map.interfaces,
        "zones": obj_map.security_zones,
        "networks": obj_map.networks,
        "routes": obj_map.static_routes,
        "bgp": obj_map.bgp,
    }

    if object_type not in type_map:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown object type '{object_type}'. Valid: {list(type_map.keys())}",
        )

    data = type_map[object_type]
    if isinstance(data, list):
        return {"items": [item.model_dump() for item in data]}
    return {"data": data}


@router.post("/preflight/run")
async def run_preflight_checks() -> PreflightResult:
    """Run preflight checks before applying any changes."""
    try:
        client = session_manager.get_client()
    except RuntimeError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    try:
        result = await run_preflight(client)
        return result
    except FDMClientError as exc:
        raise HTTPException(
            status_code=502,
            detail={"error": str(exc), "suggestion": "Check firewall connectivity."},
        ) from exc
