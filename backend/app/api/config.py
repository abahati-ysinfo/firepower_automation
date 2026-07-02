"""Config import API — load YAML/JSON configuration."""

import logging

import yaml
from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from app.models.config import Stage4Config, GlobalConfig
from app.api.phases import get_loaded_config, set_loaded_config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/config", tags=["config"])


def _parse_stage4_dict(data: dict) -> Stage4Config:
    """Parse a raw dict (from YAML or JSON) into Stage4Config,
    handling the 'global' key alias."""
    # The YAML uses 'global' but our model uses 'global_config'
    if "global" in data and "global_config" not in data:
        data["global_config"] = data.pop("global")
    return Stage4Config(**data)


@router.post("/import")
async def import_config(body: dict) -> dict:
    """Import a config from JSON body.

    Accepts either:
    - Raw stage4 config dict
    - {"format": "yaml", "content": "<yaml string>"}
    - {"format": "json", "content": {...}}
    """
    try:
        fmt = body.get("format", "json")
        content = body.get("content", body)

        if fmt == "yaml" and isinstance(content, str):
            data = yaml.safe_load(content)
        elif isinstance(content, dict):
            data = content
        else:
            raise HTTPException(400, "Invalid format. Provide JSON dict or YAML string.")

        config = _parse_stage4_dict(data)
        set_loaded_config(config)

        return {
            "status": "loaded",
            "summary": {
                "firewall_url": config.firewall.base_url,
                "zones": len(config.zones),
                "zone_names": [z.name for z in config.zones],
                "bgp_asn": config.global_config.bgp_asn,
                "bgp_router_id": config.global_config.bgp_router_id,
            },
        }

    except ValidationError as exc:
        raise HTTPException(422, detail=exc.errors()) from exc
    except yaml.YAMLError as exc:
        raise HTTPException(400, detail=f"YAML parse error: {exc}") from exc


@router.get("/current")
async def get_current_config() -> dict:
    """Get the currently loaded config."""
    try:
        config = get_loaded_config()
        return config.model_dump()
    except HTTPException:
        return {"status": "no_config_loaded"}


@router.post("/validate")
async def validate_config(body: dict) -> dict:
    """Validate a config without loading it."""
    try:
        fmt = body.get("format", "json")
        content = body.get("content", body)

        if fmt == "yaml" and isinstance(content, str):
            data = yaml.safe_load(content)
        elif isinstance(content, dict):
            data = content
        else:
            return {"valid": False, "errors": ["Invalid format"]}

        config = _parse_stage4_dict(data)

        warnings = []
        if not config.zones:
            warnings.append("No zones defined")
        for zc in config.zones:
            if zc.name != zc.name.lower():
                warnings.append(f"Zone '{zc.name}' is not lowercase")

        return {
            "valid": True,
            "warnings": warnings,
            "summary": {
                "zones": len(config.zones),
                "zone_names": [z.name for z in config.zones],
            },
        }

    except ValidationError as exc:
        return {"valid": False, "errors": exc.errors()}
    except yaml.YAMLError as exc:
        return {"valid": False, "errors": [f"YAML parse error: {exc}"]}
