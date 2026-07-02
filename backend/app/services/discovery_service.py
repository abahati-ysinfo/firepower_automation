"""Discovery service — reads live FDM objects and builds an in-memory map."""

import json
import logging
from pathlib import Path
from typing import Any

from app.core.fdm_client import FDMClient, FDMClientError
from app.core.settings import settings
from app.models.discovery import DiscoveryResult, ObjectMap, ObjectMapEntry

logger = logging.getLogger(__name__)

# Module-level cache of the last discovery result
_cached_object_map: ObjectMap | None = None


def get_cached_object_map() -> ObjectMap | None:
    return _cached_object_map


def _save_response(filename: str, data: Any) -> None:
    """Save a discovery response to the responses/ directory."""
    resp_dir = settings.response_path
    resp_dir.mkdir(parents=True, exist_ok=True)
    path = resp_dir / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    logger.debug("Saved discovery response to %s", path)


def _extract_items(data: Any) -> list[dict]:
    """Extract items list from an FDM paginated response or return as-is."""
    if isinstance(data, dict) and "items" in data:
        return data["items"]
    if isinstance(data, list):
        return data
    return [data] if data else []


async def run_discovery(
    client: FDMClient,
    virtual_router_name: str = "Global",
    parent_interface_name: str = "inside",
    parent_hardware_name: str = "GigabitEthernet0/1",
) -> DiscoveryResult:
    """Run full read-only discovery and build an object map."""
    global _cached_object_map

    warnings: list[str] = []
    obj_map = ObjectMap()

    # 1. Interfaces
    iface_data = await client.get("/devices/default/interfaces")
    iface_items = _extract_items(iface_data)
    _save_response("discovery_interfaces.json", iface_data)

    for iface in iface_items:
        entry = ObjectMapEntry(
            id=iface.get("id", ""),
            name=iface.get("name", ""),
            type=iface.get("type", ""),
            raw=iface,
        )
        obj_map.interfaces.append(entry)

        # Find parent interface
        hw = iface.get("hardwareName", "")
        name = iface.get("name", "")
        if name == parent_interface_name or hw == parent_hardware_name:
            obj_map.parent_interface_id = iface["id"]
            obj_map.parent_interface_name = name
            logger.info("Found parent interface: %s (id=%s, hw=%s)", name, iface["id"], hw)

    if not obj_map.parent_interface_id:
        warnings.append(
            f"Parent interface '{parent_interface_name}' / '{parent_hardware_name}' not found. "
            "Phase 2 (subinterfaces) will fail."
        )

    # 2. Virtual routers
    vr_data = await client.get("/devices/default/routing/virtualrouters")
    vr_items = _extract_items(vr_data)
    _save_response("discovery_virtualrouters.json", vr_data)

    for vr in vr_items:
        if vr.get("name", "").lower() == virtual_router_name.lower():
            obj_map.virtual_router_id = vr["id"]
            obj_map.virtual_router_name = vr.get("name", "")
            logger.info("Found virtual router: %s (id=%s)", vr["name"], vr["id"])
            break

    if not obj_map.virtual_router_id:
        warnings.append(
            f"Virtual router '{virtual_router_name}' not found. "
            "Phases 4 (routes) and 5 (BGP) will fail."
        )

    # 3. Security zones
    zone_data = await client.get("/object/securityzones")
    zone_items = _extract_items(zone_data)
    _save_response("discovery_securityzones.json", zone_data)

    for zone in zone_items:
        obj_map.security_zones.append(
            ObjectMapEntry(
                id=zone.get("id", ""),
                name=zone.get("name", ""),
                type=zone.get("type", "securityzone"),
                raw=zone,
            )
        )

    # 4. Network objects
    net_data = await client.get("/object/networks")
    net_items = _extract_items(net_data)
    _save_response("discovery_networks.json", net_data)

    for net in net_items:
        obj_map.networks.append(
            ObjectMapEntry(
                id=net.get("id", ""),
                name=net.get("name", ""),
                type=net.get("type", "networkobject"),
                raw=net,
            )
        )

    # 5. Static routes (requires virtual router ID)
    if obj_map.virtual_router_id:
        route_path = f"/devices/default/routing/virtualrouters/{obj_map.virtual_router_id}/staticroutes"
        try:
            route_data = await client.get(route_path)
            route_items = _extract_items(route_data)
            _save_response("discovery_staticroutes.json", route_data)

            for route in route_items:
                obj_map.static_routes.append(
                    ObjectMapEntry(
                        id=route.get("id", ""),
                        name=route.get("name", ""),
                        type=route.get("type", "staticroute"),
                        raw=route,
                    )
                )
        except FDMClientError as exc:
            warnings.append(f"Could not fetch static routes: {exc}")
            logger.warning("Static route discovery failed: %s", exc)

    # 6. BGP (requires virtual router ID)
    if obj_map.virtual_router_id:
        bgp_path = f"/devices/default/routing/virtualrouters/{obj_map.virtual_router_id}/bgp"
        try:
            bgp_data = await client.get(bgp_path)
            obj_map.bgp = bgp_data if isinstance(bgp_data, dict) else None
            _save_response("discovery_bgp.json", bgp_data)
            logger.info("BGP object found")
        except FDMClientError as exc:
            if exc.status_code == 404:
                logger.info("No BGP object exists yet (404)")
                obj_map.bgp = None
            else:
                warnings.append(f"Could not fetch BGP config: {exc}")
                logger.warning("BGP discovery failed: %s", exc)

    _cached_object_map = obj_map

    status = "warning" if warnings else "success"
    return DiscoveryResult(status=status, object_map=obj_map, warnings=warnings)
