"""Phase 3: Network Objects — create host/network objects for peers, next-hops, prefixes."""

import logging

from app.core.fdm_client import FDMClient, FDMClientError
from app.models.config import ZoneConfig
from app.models.discovery import ObjectMapEntry
from app.models.phases import DiffItem, PhasePlan, PhaseResult
from app.services.diff_engine import diff_network_object

logger = logging.getLogger(__name__)


def _build_desired_objects(zones_config: list[ZoneConfig]) -> list[dict]:
    """Build the list of desired network objects from zone config."""
    objects: list[dict] = []

    for zc in zones_config:
        # OOB /24 prefix
        objects.append({
            "name": f"net_oob_{zc.interface_name}",
            "value": zc.learned_prefix,
            "subType": "NETWORK",
        })

        # C8000 next-hop host
        objects.append({
            "name": f"host_c8000_{zc.interface_name}",
            "value": zc.c8000_next_hop,
            "subType": "HOST",
        })

        # Menz BGP peer hosts
        for idx, peer in enumerate(zc.menz_peers, start=1):
            objects.append({
                "name": f"host_menz_isn{idx}_{zc.interface_name}",
                "value": peer,
                "subType": "HOST",
            })

    return objects


def plan_networks(
    zones_config: list[ZoneConfig],
    existing_networks: list[ObjectMapEntry],
) -> PhasePlan:
    """Dry-run: compute what would happen for each network object."""
    desired = _build_desired_objects(zones_config)
    items: list[DiffItem] = []
    conflicts: list[DiffItem] = []

    for obj in desired:
        diff = diff_network_object(
            desired_name=obj["name"],
            desired_value=obj["value"],
            desired_type=obj["subType"],
            existing_networks=existing_networks,
        )
        items.append(diff)
        if diff.action == "conflict":
            conflicts.append(diff)

    deploy_required = any(item.action == "create" for item in items)

    return PhasePlan(
        phase="networks",
        items=items,
        deploy_required=deploy_required,
        conflicts=conflicts,
    )


async def apply_networks(
    client: FDMClient,
    zones_config: list[ZoneConfig],
    existing_networks: list[ObjectMapEntry],
) -> PhaseResult:
    """Apply: create missing network objects. Stop on conflicts."""
    desired = _build_desired_objects(zones_config)
    created: list[str] = []
    skipped: list[str] = []
    conflicts: list[str] = []
    errors: list[str] = []

    for obj in desired:
        diff = diff_network_object(
            desired_name=obj["name"],
            desired_value=obj["value"],
            desired_type=obj["subType"],
            existing_networks=existing_networks,
        )

        if diff.action == "skip":
            skipped.append(obj["name"])
            continue

        if diff.action == "conflict":
            conflicts.append(f"{obj['name']}: {diff.details}")
            return PhaseResult(
                phase="networks",
                status="stopped_on_conflict",
                created=created,
                skipped=skipped,
                conflicts=conflicts,
                errors=errors,
                deploy_required=bool(created),
            )

        if diff.action == "create":
            payload = {
                "name": obj["name"],
                "value": obj["value"],
                "subType": obj["subType"],
                "type": "networkobject",
            }
            try:
                await client.post("/object/networks", payload)
                created.append(obj["name"])
                logger.info("Created network object: %s = %s", obj["name"], obj["value"])
            except FDMClientError as exc:
                errors.append(f"Failed to create network object '{obj['name']}': {exc}")
                return PhaseResult(
                    phase="networks",
                    status="failed",
                    created=created,
                    skipped=skipped,
                    conflicts=conflicts,
                    errors=errors,
                    deploy_required=bool(created),
                )

    status = "success" if not errors else "partial"
    return PhaseResult(
        phase="networks",
        status=status,
        created=created,
        skipped=skipped,
        conflicts=conflicts,
        errors=errors,
        deploy_required=bool(created),
    )
