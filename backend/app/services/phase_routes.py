"""Phase 4: Static Routes — create /32 peer-reachability routes only."""

import logging

from app.core.fdm_client import FDMClient, FDMClientError
from app.models.config import ZoneConfig
from app.models.discovery import ObjectMap, ObjectMapEntry
from app.models.phases import DiffItem, PhasePlan, PhaseResult
from app.services.diff_engine import find_by_name

logger = logging.getLogger(__name__)


def _build_desired_routes(zones_config: list[ZoneConfig]) -> list[dict]:
    """Build the list of desired /32 static routes from zone config.

    Only create routes to BGP peer IPs via the C8000 next-hop.
    Do NOT create routes to OOB /24 networks (those come via BGP).
    """
    routes: list[dict] = []

    for zc in zones_config:
        for idx, peer in enumerate(zc.menz_peers, start=1):
            routes.append({
                "name": f"route_peer_isn{idx}_{zc.interface_name}",
                "network": peer,
                "network_mask": "255.255.255.255",
                "gateway": zc.c8000_next_hop,
                "interface_name": zc.interface_name,
            })

    return routes


def plan_routes(
    zones_config: list[ZoneConfig],
    obj_map: ObjectMap,
) -> PhasePlan:
    """Dry-run: compute what would happen for each static route."""
    desired = _build_desired_routes(zones_config)
    items: list[DiffItem] = []
    warnings: list[str] = []

    if not obj_map.virtual_router_id:
        return PhasePlan(
            phase="routes",
            items=[],
            warnings=["Virtual router not found. Run discovery first."],
        )

    for route in desired:
        # Simple check: does a route to this network via this gateway exist?
        found = False
        for existing in obj_map.static_routes:
            raw = existing.raw
            sel_net = raw.get("selectedNetwork", {})
            gw = raw.get("gateway", {})

            net_val = sel_net.get("value", "") if isinstance(sel_net, dict) else ""
            gw_val = gw.get("value", "") if isinstance(gw, dict) else ""

            if route["network"] in net_val and route["gateway"] in gw_val:
                found = True
                break

        if found:
            items.append(DiffItem(
                object_name=route["name"],
                object_type="staticroute",
                action="skip",
                details=f"Route to {route['network']}/32 via {route['gateway']} exists.",
            ))
        else:
            items.append(DiffItem(
                object_name=route["name"],
                object_type="staticroute",
                action="create",
                details=f"Route to {route['network']}/32 via {route['gateway']} on {route['interface_name']}.",
                desired=route,
            ))

    deploy_required = any(item.action == "create" for item in items)

    return PhasePlan(
        phase="routes",
        items=items,
        deploy_required=deploy_required,
        warnings=warnings,
    )


async def apply_routes(
    client: FDMClient,
    zones_config: list[ZoneConfig],
    obj_map: ObjectMap,
) -> PhaseResult:
    """Apply: create missing /32 peer-reachability static routes."""
    if not obj_map.virtual_router_id:
        return PhaseResult(
            phase="routes",
            status="failed",
            errors=["Virtual router not found. Run discovery first."],
        )

    plan = plan_routes(zones_config, obj_map)
    created: list[str] = []
    skipped: list[str] = []
    errors: list[str] = []

    route_base = f"/devices/default/routing/virtualrouters/{obj_map.virtual_router_id}/staticroutes"

    for item in plan.items:
        if item.action == "skip":
            skipped.append(item.object_name)
            continue

        if item.action == "create" and item.desired:
            # Find the interface object for the egress interface
            iface_entry = find_by_name(
                obj_map.interfaces,
                item.desired["interface_name"],
                case_insensitive=True,
            )

            # Build the network object reference for the /32 host
            network_ref = {
                "value": f"{item.desired['network']}/32",
                "type": "networkobject",
                "subType": "HOST",
                "name": f"host_peer_{item.desired['network'].replace('.', '_')}",
            }

            gateway_ref = {
                "value": item.desired["gateway"],
                "type": "networkobject",
                "subType": "HOST",
            }

            payload = {
                "type": "staticrouteentry",
                "isTunneled": False,
                "metricValue": 1,
                "selectedNetwork": network_ref,
                "gateway": gateway_ref,
            }

            if iface_entry:
                payload["iface"] = {
                    "id": iface_entry.id,
                    "name": iface_entry.name,
                    "type": iface_entry.raw.get("type", "subinterface"),
                }

            try:
                await client.post(route_base, payload)
                created.append(item.object_name)
                logger.info(
                    "Created static route: %s/32 via %s on %s",
                    item.desired["network"],
                    item.desired["gateway"],
                    item.desired["interface_name"],
                )
            except FDMClientError as exc:
                errors.append(f"Failed to create route '{item.object_name}': {exc}")
                return PhaseResult(
                    phase="routes",
                    status="failed",
                    created=created,
                    skipped=skipped,
                    errors=errors,
                    deploy_required=bool(created),
                )

    status = "success" if not errors else "partial"
    return PhaseResult(
        phase="routes",
        status=status,
        created=created,
        skipped=skipped,
        errors=errors,
        deploy_required=bool(created),
    )
