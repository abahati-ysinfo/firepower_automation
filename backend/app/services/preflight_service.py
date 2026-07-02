"""Preflight checks — validates environment before any apply phase."""

import logging
from typing import Any

from app.core.fdm_client import FDMClient, FDMClientError
from app.models.deploy import PreflightResult

logger = logging.getLogger(__name__)


async def run_preflight(
    client: FDMClient,
    parent_interface_name: str = "inside",
    parent_hardware_name: str = "GigabitEthernet0/1",
    virtual_router_name: str = "Global",
) -> PreflightResult:
    """Run preflight checks before applying any changes.

    Checks:
    1. API availability / FTD version
    2. Current deployment status
    3. Pending changes
    4. Parent interface exists
    5. Virtual router exists
    6. Existing target subinterfaces
    7. Existing BGP object
    """
    checks: list[dict[str, Any]] = []
    warnings: list[str] = []
    errors: list[str] = []
    pending_changes = False

    # 1. API version / device info
    try:
        device_info = await client.get("/devices/default")
        sw_version = device_info.get("softwareVersion", "unknown")
        hostname = device_info.get("hostname", "unknown")
        checks.append({
            "check": "api_version",
            "status": "pass",
            "detail": f"FTD {sw_version} on {hostname}",
        })
    except FDMClientError as exc:
        errors.append(f"Cannot reach FDM API: {exc}")
        checks.append({"check": "api_version", "status": "fail", "detail": str(exc)})
        return PreflightResult(
            status="fail", checks=checks, warnings=warnings, errors=errors,
            pending_changes_exist=False,
        )

    # 2. Deployment status
    try:
        deploy_info = await client.get("/operational/deploy")
        deploy_items = deploy_info if isinstance(deploy_info, list) else (
            deploy_info.get("items", [deploy_info]) if isinstance(deploy_info, dict) else []
        )
        checks.append({
            "check": "deployment_status",
            "status": "pass",
            "detail": "Deployment endpoint reachable",
        })
    except FDMClientError:
        checks.append({
            "check": "deployment_status",
            "status": "warn",
            "detail": "Could not check deployment status",
        })

    # 3. Pending changes
    try:
        pending = await client.get("/operational/pendingchanges")
        pending_items = pending if isinstance(pending, list) else (
            pending.get("items", []) if isinstance(pending, dict) else []
        )
        if pending_items:
            pending_changes = True
            warnings.append(
                f"There are {len(pending_items)} pending change(s) made outside this tool. "
                "Deploying will include those changes. Review before proceeding."
            )
            checks.append({
                "check": "pending_changes",
                "status": "warn",
                "detail": f"{len(pending_items)} pending change(s) found",
            })
        else:
            checks.append({
                "check": "pending_changes",
                "status": "pass",
                "detail": "No pending changes",
            })
    except FDMClientError:
        checks.append({
            "check": "pending_changes",
            "status": "warn",
            "detail": "Could not check pending changes",
        })

    # 4. Parent interface
    try:
        ifaces = await client.get("/devices/default/interfaces")
        items = ifaces.get("items", ifaces) if isinstance(ifaces, dict) else ifaces
        parent_found = False
        for iface in items:
            name = iface.get("name", "")
            hw = iface.get("hardwareName", "")
            if name == parent_interface_name or hw == parent_hardware_name:
                parent_found = True
                checks.append({
                    "check": "parent_interface",
                    "status": "pass",
                    "detail": f"Found {name} ({hw}), id={iface.get('id', 'N/A')}",
                })
                break
        if not parent_found:
            errors.append(
                f"Parent interface '{parent_interface_name}' / '{parent_hardware_name}' not found."
            )
            checks.append({
                "check": "parent_interface",
                "status": "fail",
                "detail": "Parent interface not found",
            })
    except FDMClientError as exc:
        errors.append(f"Cannot fetch interfaces: {exc}")
        checks.append({"check": "parent_interface", "status": "fail", "detail": str(exc)})

    # 5. Virtual router
    vr_id = None
    try:
        vr_data = await client.get("/devices/default/routing/virtualrouters")
        vr_items = vr_data.get("items", vr_data) if isinstance(vr_data, dict) else vr_data
        for vr in vr_items:
            if vr.get("name", "").lower() == virtual_router_name.lower():
                vr_id = vr["id"]
                checks.append({
                    "check": "virtual_router",
                    "status": "pass",
                    "detail": f"Found '{vr.get('name')}', id={vr_id}",
                })
                break
        if vr_id is None:
            errors.append(f"Virtual router '{virtual_router_name}' not found.")
            checks.append({
                "check": "virtual_router",
                "status": "fail",
                "detail": "Virtual router not found",
            })
    except FDMClientError as exc:
        errors.append(f"Cannot fetch virtual routers: {exc}")
        checks.append({"check": "virtual_router", "status": "fail", "detail": str(exc)})

    # 6. Existing subinterfaces (informational)
    subif_count = 0
    if isinstance(ifaces, dict):
        items = ifaces.get("items", [])
    elif isinstance(ifaces, list):
        items = ifaces
    else:
        items = []
    for iface in items:
        hw = iface.get("hardwareName", "")
        if "." in hw and hw.startswith(parent_hardware_name):
            subif_count += 1
    checks.append({
        "check": "existing_subinterfaces",
        "status": "info",
        "detail": f"{subif_count} subinterface(s) found on {parent_hardware_name}",
    })

    # 7. Existing BGP object
    if vr_id:
        try:
            bgp_data = await client.get(
                f"/devices/default/routing/virtualrouters/{vr_id}/bgp"
            )
            checks.append({
                "check": "existing_bgp",
                "status": "info",
                "detail": "BGP object exists",
            })
        except FDMClientError as exc:
            if exc.status_code == 404:
                checks.append({
                    "check": "existing_bgp",
                    "status": "info",
                    "detail": "No BGP object (will be created)",
                })
            else:
                checks.append({
                    "check": "existing_bgp",
                    "status": "warn",
                    "detail": f"Cannot check BGP: {exc}",
                })

    overall = "fail" if errors else ("warn" if warnings else "pass")
    return PreflightResult(
        status=overall,
        checks=checks,
        warnings=warnings,
        errors=errors,
        pending_changes_exist=pending_changes,
    )
