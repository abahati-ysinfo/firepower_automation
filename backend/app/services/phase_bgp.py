"""Phase 5: BGP — create or update BGP config under the virtual router."""

import logging
from typing import Any

from app.core.fdm_client import FDMClient, FDMClientError
from app.models.config import BGPConfig, ZoneConfig
from app.models.discovery import ObjectMap
from app.models.phases import DiffItem, PhasePlan, PhaseResult

logger = logging.getLogger(__name__)


def _build_neighbor_list(
    zones_config: list[ZoneConfig],
    menz_asn: int,
    ebgp_multihop: int,
    default_originate: bool,
) -> list[dict]:
    """Build the list of BGP neighbor dicts from zone config."""
    neighbors = []
    for zc in zones_config:
        for peer in zc.menz_peers:
            neighbors.append({
                "ipAddress": peer,
                "remoteAs": menz_asn,
                "ebgpMultiHop": ebgp_multihop,
                "defaultOriginate": default_originate,
                "enabled": True,
            })
    return neighbors


def plan_bgp(
    zones_config: list[ZoneConfig],
    bgp_config: BGPConfig,
    bgp_asn: int,
    bgp_router_id: str,
    menz_asn: int,
    obj_map: ObjectMap,
) -> PhasePlan:
    """Dry-run: check if BGP object exists, compare desired vs live."""
    items: list[DiffItem] = []
    warnings: list[str] = []

    if not obj_map.virtual_router_id:
        return PhasePlan(
            phase="bgp",
            items=[],
            warnings=["Virtual router not found. Run discovery first."],
        )

    desired_neighbors = _build_neighbor_list(
        zones_config, menz_asn, bgp_config.ebgp_multihop, bgp_config.default_originate
    )

    if obj_map.bgp is None:
        items.append(DiffItem(
            object_name="bgp",
            object_type="bgp",
            action="create",
            details=f"BGP object does not exist. Will create with AS {bgp_asn}, "
                    f"router-id {bgp_router_id}, {len(desired_neighbors)} neighbors.",
            desired={
                "asNumber": bgp_asn,
                "routerId": bgp_router_id,
                "neighbors": len(desired_neighbors),
            },
        ))
    else:
        # BGP exists — compare key fields
        existing_as = obj_map.bgp.get("asNumber", "")
        existing_rid = obj_map.bgp.get("routerId", "")
        diffs = []
        if str(existing_as) != str(bgp_asn):
            diffs.append(f"AS: {existing_as} vs desired {bgp_asn}")
        if existing_rid != bgp_router_id:
            diffs.append(f"Router-ID: {existing_rid} vs desired {bgp_router_id}")

        if diffs:
            items.append(DiffItem(
                object_name="bgp",
                object_type="bgp",
                action="conflict",
                details=f"BGP object exists but differs: {'; '.join(diffs)}. "
                        "Use update mode to modify.",
                existing=obj_map.bgp,
            ))
        else:
            items.append(DiffItem(
                object_name="bgp",
                object_type="bgp",
                action="skip",
                details=f"BGP object exists with AS {existing_as}, router-id {existing_rid}.",
                existing=obj_map.bgp,
            ))

    deploy_required = any(item.action == "create" for item in items)

    return PhasePlan(
        phase="bgp",
        items=items,
        deploy_required=deploy_required,
        warnings=warnings,
    )


async def apply_bgp(
    client: FDMClient,
    zones_config: list[ZoneConfig],
    bgp_config: BGPConfig,
    bgp_asn: int,
    bgp_router_id: str,
    menz_asn: int,
    obj_map: ObjectMap,
) -> PhaseResult:
    """Apply: create or validate BGP config.

    Uses the hard-coded path pattern:
    /devices/default/routing/virtualrouters/{vrId}/bgp

    Default behavior: create if missing, stop on differences.
    """
    if not obj_map.virtual_router_id:
        return PhaseResult(
            phase="bgp",
            status="failed",
            errors=["Virtual router not found. Run discovery first."],
        )

    bgp_path = f"/devices/default/routing/virtualrouters/{obj_map.virtual_router_id}/bgp"

    plan = plan_bgp(zones_config, bgp_config, bgp_asn, bgp_router_id, menz_asn, obj_map)

    created: list[str] = []
    skipped: list[str] = []
    conflicts: list[str] = []
    errors: list[str] = []

    for item in plan.items:
        if item.action == "skip":
            skipped.append("bgp")
            continue

        if item.action == "conflict":
            conflicts.append(f"bgp: {item.details}")
            return PhaseResult(
                phase="bgp",
                status="stopped_on_conflict",
                created=created,
                skipped=skipped,
                conflicts=conflicts,
                errors=errors,
            )

        if item.action == "create":
            neighbors = _build_neighbor_list(
                zones_config, menz_asn,
                bgp_config.ebgp_multihop, bgp_config.default_originate,
            )

            payload: dict[str, Any] = {
                "type": "bgp",
                "asNumber": str(bgp_asn),
                "routerId": bgp_router_id,
                "addressFamilyIPv4": {
                    "type": "bgpaddressfamilyipv4",
                    "defaultInformationOriginate": bgp_config.default_originate,
                    "autoSummary": False,
                    "neighbors": neighbors,
                    "redistributeConnected": bgp_config.redistribute_connected,
                    "redistributeStatic": bgp_config.redistribute_static,
                    "networks": [
                        {"ipAddress": ns} for ns in bgp_config.network_statements
                    ] if bgp_config.network_statements else [],
                },
            }

            try:
                await client.post(bgp_path, payload)
                created.append("bgp")
                logger.info(
                    "Created BGP config: AS %s, router-id %s, %d neighbors",
                    bgp_asn, bgp_router_id, len(neighbors),
                )
            except FDMClientError as exc:
                errors.append(f"Failed to create BGP config: {exc}")
                return PhaseResult(
                    phase="bgp",
                    status="failed",
                    created=created,
                    skipped=skipped,
                    conflicts=conflicts,
                    errors=errors,
                )

    status = "success" if not errors else "partial"
    return PhaseResult(
        phase="bgp",
        status=status,
        created=created,
        skipped=skipped,
        conflicts=conflicts,
        errors=errors,
        deploy_required=bool(created),
    )
