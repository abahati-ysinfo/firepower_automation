"""Phase runner API — plan/apply for zones, subinterfaces, networks, routes, BGP."""

import logging

import yaml
from fastapi import APIRouter, HTTPException

from app.core import session_manager
from app.core.fdm_client import FDMClientError
from app.models.config import Stage4Config, BGPConfig, ZoneConfig, GlobalConfig
from app.services import discovery_service
from app.services.phase_zones import plan_zones, apply_zones
from app.services.phase_subinterfaces import plan_subinterfaces, apply_subinterfaces
from app.services.phase_networks import plan_networks, apply_networks
from app.services.phase_routes import plan_routes, apply_routes
from app.services.phase_bgp import plan_bgp, apply_bgp

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/phases", tags=["phases"])

# In-memory loaded config
_loaded_config: Stage4Config | None = None


def get_loaded_config() -> Stage4Config:
    global _loaded_config
    if _loaded_config is None:
        raise HTTPException(
            status_code=400,
            detail="No config loaded. Import a config file first.",
        )
    return _loaded_config


def set_loaded_config(config: Stage4Config) -> None:
    global _loaded_config
    _loaded_config = config


VALID_PHASES = ["zones", "subinterfaces", "networks", "routes", "bgp"]


def _require_discovery():
    obj_map = discovery_service.get_cached_object_map()
    if obj_map is None:
        raise HTTPException(
            status_code=400,
            detail="No discovery data. Run discovery first.",
        )
    return obj_map


@router.post("/{phase}/plan")
async def phase_plan(phase: str) -> dict:
    """Dry-run a phase: show what would be created/skipped/conflicted."""
    if phase not in VALID_PHASES:
        raise HTTPException(400, f"Invalid phase '{phase}'. Valid: {VALID_PHASES}")

    config = get_loaded_config()
    obj_map = _require_discovery()

    if phase == "zones":
        result = plan_zones(config.zones, obj_map.security_zones)
    elif phase == "subinterfaces":
        result = plan_subinterfaces(
            config.zones, obj_map, config.global_config.parent_hardware_name
        )
    elif phase == "networks":
        result = plan_networks(config.zones, obj_map.networks)
    elif phase == "routes":
        result = plan_routes(config.zones, obj_map)
    elif phase == "bgp":
        result = plan_bgp(
            config.zones,
            config.bgp,
            config.global_config.bgp_asn,
            config.global_config.bgp_router_id,
            config.global_config.menz_asn,
            obj_map,
        )
    else:
        raise HTTPException(400, f"Unknown phase: {phase}")

    return result.model_dump()


@router.post("/{phase}/apply")
async def phase_apply(phase: str) -> dict:
    """Apply a phase: create missing objects, stop on conflicts."""
    if phase not in VALID_PHASES:
        raise HTTPException(400, f"Invalid phase '{phase}'. Valid: {VALID_PHASES}")

    try:
        client = session_manager.get_client()
    except RuntimeError as exc:
        raise HTTPException(401, str(exc)) from exc

    config = get_loaded_config()
    obj_map = _require_discovery()

    try:
        if phase == "zones":
            result = await apply_zones(client, config.zones, obj_map.security_zones)
        elif phase == "subinterfaces":
            result = await apply_subinterfaces(
                client, config.zones, obj_map, config.global_config.parent_hardware_name
            )
        elif phase == "networks":
            result = await apply_networks(client, config.zones, obj_map.networks)
        elif phase == "routes":
            result = await apply_routes(client, config.zones, obj_map)
        elif phase == "bgp":
            result = await apply_bgp(
                client,
                config.zones,
                config.bgp,
                config.global_config.bgp_asn,
                config.global_config.bgp_router_id,
                config.global_config.menz_asn,
                obj_map,
            )
        else:
            raise HTTPException(400, f"Unknown phase: {phase}")

        return result.model_dump()

    except FDMClientError as exc:
        raise HTTPException(
            502,
            detail={
                "error": str(exc),
                "phase": phase,
                "method": exc.method,
                "url": exc.url,
                "status_code": exc.status_code,
                "response_body": exc.response_body,
                "suggestion": "Check firewall connectivity and review the error.",
            },
        ) from exc


@router.post("/apply-all")
async def apply_all_phases() -> dict:
    """Apply all phases sequentially. Stops on first failure/conflict."""
    results = {}
    for phase in VALID_PHASES:
        result = await phase_apply(phase)
        results[phase] = result
        if result.get("status") in ("failed", "stopped_on_conflict"):
            return {
                "status": "stopped",
                "stopped_at_phase": phase,
                "results": results,
            }

    return {"status": "success", "results": results}


@router.get("/status")
async def phases_status() -> dict:
    """Return current config and discovery state."""
    config = None
    try:
        config = get_loaded_config()
    except HTTPException:
        pass

    obj_map = discovery_service.get_cached_object_map()

    return {
        "config_loaded": config is not None,
        "discovery_run": obj_map is not None,
        "zones_count": len(config.zones) if config else 0,
        "valid_phases": VALID_PHASES,
    }
