"""Phase 2: Subinterfaces — create VLAN subinterfaces on the parent interface."""

import logging

from app.core.fdm_client import FDMClient, FDMClientError
from app.models.config import ZoneConfig
from app.models.discovery import ObjectMap, ObjectMapEntry
from app.models.phases import DiffItem, PhasePlan, PhaseResult
from app.services.diff_engine import diff_subinterface, find_by_name

logger = logging.getLogger(__name__)


def plan_subinterfaces(
    zones_config: list[ZoneConfig],
    obj_map: ObjectMap,
    parent_hardware_name: str,
) -> PhasePlan:
    """Dry-run: compute what would happen for each subinterface."""
    items: list[DiffItem] = []
    warnings: list[str] = []
    conflicts: list[DiffItem] = []

    if not obj_map.parent_interface_id:
        return PhasePlan(
            phase="subinterfaces",
            items=[],
            warnings=["Parent interface not found. Run discovery first."],
            conflicts=[],
        )

    for zc in zones_config:
        diff = diff_subinterface(
            desired_name=zc.interface_name,
            desired_vlan=zc.vlan,
            desired_ip=zc.ip,
            desired_mask=zc.mask,
            desired_zone_name=zc.name,
            existing_interfaces=obj_map.interfaces,
            parent_hardware_name=parent_hardware_name,
        )
        items.append(diff)
        if diff.action == "conflict":
            conflicts.append(diff)

    deploy_required = any(item.action == "create" for item in items)

    return PhasePlan(
        phase="subinterfaces",
        items=items,
        deploy_required=deploy_required,
        warnings=warnings,
        conflicts=conflicts,
    )


async def apply_subinterfaces(
    client: FDMClient,
    zones_config: list[ZoneConfig],
    obj_map: ObjectMap,
    parent_hardware_name: str,
) -> PhaseResult:
    """Apply: create missing subinterfaces.

    Default behavior: skip matching, create missing, STOP on differences.
    """
    created: list[str] = []
    skipped: list[str] = []
    conflicts: list[str] = []
    errors: list[str] = []

    if not obj_map.parent_interface_id:
        return PhaseResult(
            phase="subinterfaces",
            status="failed",
            errors=["Parent interface not found. Run discovery first."],
        )

    for zc in zones_config:
        diff = diff_subinterface(
            desired_name=zc.interface_name,
            desired_vlan=zc.vlan,
            desired_ip=zc.ip,
            desired_mask=zc.mask,
            desired_zone_name=zc.name,
            existing_interfaces=obj_map.interfaces,
            parent_hardware_name=parent_hardware_name,
        )

        if diff.action == "skip":
            skipped.append(zc.interface_name)
            continue

        if diff.action == "conflict":
            conflicts.append(f"{zc.interface_name}: {diff.details}")
            return PhaseResult(
                phase="subinterfaces",
                status="stopped_on_conflict",
                created=created,
                skipped=skipped,
                conflicts=conflicts,
                errors=errors,
                deploy_required=bool(created),
            )

        if diff.action == "create":
            # Find the zone ID for this subinterface
            zone_entry = find_by_name(
                obj_map.security_zones, zc.name, case_insensitive=True
            )
            zone_ref = None
            if zone_entry:
                zone_ref = {
                    "id": zone_entry.id,
                    "name": zone_entry.name,
                    "type": "securityzone",
                }

            payload = {
                "name": zc.interface_name,
                "hardwareName": f"{parent_hardware_name}.{zc.vlan}",
                "subIntfId": zc.vlan,
                "type": "subinterface",
                "enabled": True,
                "managementOnly": False,
                "ipv4": {
                    "ipType": "STATIC",
                    "ipAddress": {
                        "ipAddress": zc.ip,
                        "netmask": zc.mask,
                        "type": "haipv4address",
                    },
                    "type": "interfaceipv4",
                },
                "parentInterface": {
                    "id": obj_map.parent_interface_id,
                    "name": obj_map.parent_interface_name,
                    "type": "physicalinterface",
                },
            }

            if zone_ref:
                payload["securityZone"] = zone_ref

            try:
                await client.post("/devices/default/interfaces", payload)
                created.append(zc.interface_name)
                logger.info("Created subinterface: %s (VLAN %d)", zc.interface_name, zc.vlan)
            except FDMClientError as exc:
                errors.append(f"Failed to create subinterface '{zc.interface_name}': {exc}")
                return PhaseResult(
                    phase="subinterfaces",
                    status="failed",
                    created=created,
                    skipped=skipped,
                    conflicts=conflicts,
                    errors=errors,
                    deploy_required=bool(created),
                )

    status = "success" if not errors else "partial"
    return PhaseResult(
        phase="subinterfaces",
        status=status,
        created=created,
        skipped=skipped,
        conflicts=conflicts,
        errors=errors,
        deploy_required=bool(created),
    )
