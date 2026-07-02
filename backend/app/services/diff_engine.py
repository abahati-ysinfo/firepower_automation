"""Diff engine — compares desired config against live FDM objects."""

import logging
from typing import Any

from app.models.discovery import ObjectMapEntry
from app.models.phases import DiffItem

logger = logging.getLogger(__name__)


def find_by_name(
    objects: list[ObjectMapEntry],
    name: str,
    case_insensitive: bool = True,
) -> ObjectMapEntry | None:
    """Find an object by name, optionally case-insensitive."""
    for obj in objects:
        if case_insensitive:
            if obj.name.lower() == name.lower():
                return obj
        else:
            if obj.name == name:
                return obj
    return None


def diff_zone(
    desired_name: str,
    existing_zones: list[ObjectMapEntry],
) -> DiffItem:
    """Diff a desired security zone against existing zones."""
    existing = find_by_name(existing_zones, desired_name, case_insensitive=True)

    if existing is None:
        return DiffItem(
            object_name=desired_name,
            object_type="securityzone",
            action="create",
            details=f"Zone '{desired_name}' does not exist. Will be created.",
        )

    # Case mismatch warning
    details = ""
    if existing.name != desired_name:
        details = (
            f"WARNING: Existing uppercase object reused; "
            f"desired naming standard is lowercase. "
            f"Found '{existing.name}', desired '{desired_name}'."
        )

    return DiffItem(
        object_name=desired_name,
        object_type="securityzone",
        action="skip",
        details=details or f"Zone '{existing.name}' already exists.",
        existing=existing.raw,
    )


def diff_subinterface(
    desired_name: str,
    desired_vlan: int,
    desired_ip: str,
    desired_mask: str,
    desired_zone_name: str,
    existing_interfaces: list[ObjectMapEntry],
    parent_hardware_name: str,
) -> DiffItem:
    """Diff a desired subinterface against existing interfaces."""
    # Look for existing subinterface by name or VLAN
    existing = find_by_name(existing_interfaces, desired_name, case_insensitive=True)

    if existing is None:
        # Also check by hardware name (e.g., GigabitEthernet0/1.3110)
        expected_hw = f"{parent_hardware_name}.{desired_vlan}"
        for iface in existing_interfaces:
            if iface.raw.get("hardwareName", "") == expected_hw:
                existing = iface
                break

    if existing is None:
        return DiffItem(
            object_name=desired_name,
            object_type="subinterface",
            action="create",
            details=f"Subinterface '{desired_name}' (VLAN {desired_vlan}) does not exist.",
            desired={
                "name": desired_name,
                "vlan": desired_vlan,
                "ip": desired_ip,
                "mask": desired_mask,
                "zone": desired_zone_name,
            },
        )

    # Subinterface exists — check for differences
    raw = existing.raw
    existing_ip = ""
    ipv4 = raw.get("ipv4", {})
    if isinstance(ipv4, dict):
        addr_info = ipv4.get("ipAddress", {})
        if isinstance(addr_info, dict):
            existing_ip = addr_info.get("ipAddress", "")
            existing_mask = addr_info.get("netmask", "")

    existing_zone_name = ""
    zone_ref = raw.get("securityZone", {})
    if isinstance(zone_ref, dict):
        existing_zone_name = zone_ref.get("name", "")

    differences = []
    if existing_ip and existing_ip != desired_ip:
        differences.append(f"IP: {existing_ip} vs desired {desired_ip}")
    if existing_zone_name and existing_zone_name.lower() != desired_zone_name.lower():
        differences.append(f"Zone: {existing_zone_name} vs desired {desired_zone_name}")

    if differences:
        return DiffItem(
            object_name=desired_name,
            object_type="subinterface",
            action="conflict",
            details=f"Subinterface exists but differs: {'; '.join(differences)}. "
                    "Use update mode to modify.",
            existing=raw,
            desired={
                "name": desired_name,
                "vlan": desired_vlan,
                "ip": desired_ip,
                "mask": desired_mask,
                "zone": desired_zone_name,
            },
        )

    return DiffItem(
        object_name=desired_name,
        object_type="subinterface",
        action="skip",
        details=f"Subinterface '{existing.name}' already exists and matches.",
        existing=raw,
    )


def diff_network_object(
    desired_name: str,
    desired_value: str,
    desired_type: str,
    existing_networks: list[ObjectMapEntry],
) -> DiffItem:
    """Diff a desired network object against existing objects."""
    existing = find_by_name(existing_networks, desired_name, case_insensitive=True)

    if existing is None:
        return DiffItem(
            object_name=desired_name,
            object_type="networkobject",
            action="create",
            details=f"Network object '{desired_name}' does not exist.",
            desired={"name": desired_name, "value": desired_value, "subType": desired_type},
        )

    # Check value match
    existing_value = existing.raw.get("value", "")
    if existing_value != desired_value:
        return DiffItem(
            object_name=desired_name,
            object_type="networkobject",
            action="conflict",
            details=f"Network object exists but value differs: '{existing_value}' vs desired '{desired_value}'.",
            existing=existing.raw,
            desired={"name": desired_name, "value": desired_value, "subType": desired_type},
        )

    case_warn = ""
    if existing.name != desired_name:
        case_warn = (
            f" WARNING: Existing name '{existing.name}' differs in case from desired '{desired_name}'."
        )

    return DiffItem(
        object_name=desired_name,
        object_type="networkobject",
        action="skip",
        details=f"Network object '{existing.name}' already exists and matches.{case_warn}",
        existing=existing.raw,
    )


def diff_static_route(
    desired_name: str,
    desired_network: str,
    desired_gateway: str,
    desired_interface_name: str,
    existing_routes: list[ObjectMapEntry],
) -> DiffItem:
    """Diff a desired static route against existing routes."""
    # Routes don't always have unique names; match by network + gateway
    for route in existing_routes:
        raw = route.raw
        route_net = raw.get("selectedNetwork", {})
        route_gw = raw.get("gateway", {})

        net_value = ""
        if isinstance(route_net, dict):
            net_value = route_net.get("value", route_net.get("name", ""))
        gw_value = ""
        if isinstance(route_gw, dict):
            gw_value = route_gw.get("value", route_gw.get("name", ""))

        if net_value == desired_network and gw_value == desired_gateway:
            return DiffItem(
                object_name=desired_name,
                object_type="staticroute",
                action="skip",
                details=f"Static route to {desired_network} via {desired_gateway} already exists.",
                existing=raw,
            )

    return DiffItem(
        object_name=desired_name,
        object_type="staticroute",
        action="create",
        details=f"Static route to {desired_network} via {desired_gateway} via {desired_interface_name}.",
        desired={
            "name": desired_name,
            "network": desired_network,
            "gateway": desired_gateway,
            "interface": desired_interface_name,
        },
    )
