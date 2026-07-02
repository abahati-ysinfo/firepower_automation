"""Phase 1: Security Zones — create missing zones with case-insensitive dedup."""

import logging

from app.core.fdm_client import FDMClient, FDMClientError
from app.models.config import ZoneConfig
from app.models.discovery import ObjectMapEntry
from app.models.phases import DiffItem, PhasePlan, PhaseResult
from app.services.diff_engine import diff_zone

logger = logging.getLogger(__name__)


def plan_zones(
    zones_config: list[ZoneConfig],
    existing_zones: list[ObjectMapEntry],
) -> PhasePlan:
    """Dry-run: compute what would happen for each zone."""
    items: list[DiffItem] = []
    warnings: list[str] = []
    conflicts: list[DiffItem] = []

    for zc in zones_config:
        diff = diff_zone(zc.name, existing_zones)
        items.append(diff)
        if diff.action == "conflict":
            conflicts.append(diff)
        if diff.details and "WARNING" in diff.details:
            warnings.append(diff.details)

    deploy_required = any(item.action == "create" for item in items)

    return PhasePlan(
        phase="zones",
        items=items,
        deploy_required=deploy_required,
        warnings=warnings,
        conflicts=conflicts,
    )


async def apply_zones(
    client: FDMClient,
    zones_config: list[ZoneConfig],
    existing_zones: list[ObjectMapEntry],
) -> PhaseResult:
    """Apply: create missing security zones.

    Default behavior: skip matching, create missing, STOP on conflicts.
    """
    created: list[str] = []
    skipped: list[str] = []
    conflicts: list[str] = []
    errors: list[str] = []

    for zc in zones_config:
        diff = diff_zone(zc.name, existing_zones)

        if diff.action == "skip":
            skipped.append(zc.name)
            if diff.details and "WARNING" in diff.details:
                logger.warning(diff.details)
            continue

        if diff.action == "conflict":
            conflicts.append(f"{zc.name}: {diff.details}")
            return PhaseResult(
                phase="zones",
                status="stopped_on_conflict",
                created=created,
                skipped=skipped,
                conflicts=conflicts,
                errors=errors,
                deploy_required=bool(created),
            )

        if diff.action == "create":
            try:
                payload = {
                    "name": zc.name,
                    "type": "securityzone",
                }
                await client.post("/object/securityzones", payload)
                created.append(zc.name)
                logger.info("Created security zone: %s", zc.name)
            except FDMClientError as exc:
                errors.append(f"Failed to create zone '{zc.name}': {exc}")
                return PhaseResult(
                    phase="zones",
                    status="failed",
                    created=created,
                    skipped=skipped,
                    conflicts=conflicts,
                    errors=errors,
                    deploy_required=bool(created),
                )

    status = "success" if not errors else "partial"
    return PhaseResult(
        phase="zones",
        status=status,
        created=created,
        skipped=skipped,
        conflicts=conflicts,
        errors=errors,
        deploy_required=bool(created),
    )
