"""Verification service — read-only API checks and suggested CLI commands."""

import logging
from typing import Any

from app.core.fdm_client import FDMClient, FDMClientError

logger = logging.getLogger(__name__)

CLI_COMMANDS = [
    "show bgp summary",
    "show bgp",
    "show route",
    "show route bgp",
    "show interface ip brief",
]


async def run_verification(client: FDMClient, virtual_router_id: str | None = None) -> dict:
    """Run read-only API verification of deployed config."""
    results: dict[str, Any] = {
        "status": "success",
        "checks": [],
        "errors": [],
        "cli_commands": CLI_COMMANDS,
    }

    # Check interfaces
    try:
        ifaces = await client.get("/devices/default/interfaces")
        items = ifaces.get("items", ifaces) if isinstance(ifaces, dict) else ifaces
        subifs = [
            i for i in items
            if "." in i.get("hardwareName", "")
        ]
        results["checks"].append({
            "check": "interfaces",
            "status": "pass",
            "detail": f"{len(items)} interface(s), {len(subifs)} subinterface(s)",
        })
    except FDMClientError as exc:
        results["errors"].append(f"Interface check failed: {exc}")

    # Check security zones
    try:
        zones = await client.get("/object/securityzones")
        items = zones.get("items", zones) if isinstance(zones, dict) else zones
        results["checks"].append({
            "check": "security_zones",
            "status": "pass",
            "detail": f"{len(items)} zone(s)",
        })
    except FDMClientError as exc:
        results["errors"].append(f"Zone check failed: {exc}")

    # Check static routes
    if virtual_router_id:
        try:
            routes = await client.get(
                f"/devices/default/routing/virtualrouters/{virtual_router_id}/staticroutes"
            )
            items = routes.get("items", routes) if isinstance(routes, dict) else routes
            results["checks"].append({
                "check": "static_routes",
                "status": "pass",
                "detail": f"{len(items)} static route(s)",
            })
        except FDMClientError as exc:
            results["errors"].append(f"Route check failed: {exc}")

    # Check BGP
    if virtual_router_id:
        try:
            bgp = await client.get(
                f"/devices/default/routing/virtualrouters/{virtual_router_id}/bgp"
            )
            bgp_as = bgp.get("asNumber", "N/A") if isinstance(bgp, dict) else "N/A"
            results["checks"].append({
                "check": "bgp",
                "status": "pass",
                "detail": f"BGP AS {bgp_as} configured",
            })
        except FDMClientError as exc:
            if exc.status_code == 404:
                results["checks"].append({
                    "check": "bgp",
                    "status": "warn",
                    "detail": "No BGP object found",
                })
            else:
                results["errors"].append(f"BGP check failed: {exc}")

    if results["errors"]:
        results["status"] = "partial"

    return results
