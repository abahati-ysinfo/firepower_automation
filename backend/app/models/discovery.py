from typing import Any

from pydantic import BaseModel


class ObjectMapEntry(BaseModel):
    id: str
    name: str
    type: str
    raw: dict[str, Any] = {}


class ObjectMap(BaseModel):
    """In-memory map of discovered FDM objects."""

    virtual_router_id: str | None = None
    virtual_router_name: str | None = None
    parent_interface_id: str | None = None
    parent_interface_name: str | None = None
    interfaces: list[ObjectMapEntry] = []
    security_zones: list[ObjectMapEntry] = []
    networks: list[ObjectMapEntry] = []
    static_routes: list[ObjectMapEntry] = []
    bgp: dict[str, Any] | None = None


class DiscoveryResult(BaseModel):
    """Full discovery output returned to the UI."""

    status: str
    object_map: ObjectMap
    warnings: list[str] = []
