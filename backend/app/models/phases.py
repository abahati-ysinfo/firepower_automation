from typing import Any

from pydantic import BaseModel


class DiffItem(BaseModel):
    """Single object diff: what exists vs what is desired."""

    object_name: str
    object_type: str
    action: str  # "skip" | "create" | "update" | "conflict"
    details: str = ""
    existing: dict[str, Any] | None = None
    desired: dict[str, Any] | None = None


class PhasePlan(BaseModel):
    """Dry-run result for a phase."""

    phase: str
    items: list[DiffItem] = []
    deploy_required: bool = False
    warnings: list[str] = []
    conflicts: list[DiffItem] = []


class PhaseResult(BaseModel):
    """Result after applying a phase."""

    phase: str
    status: str  # "success" | "partial" | "failed" | "stopped_on_conflict"
    created: list[str] = []
    skipped: list[str] = []
    updated: list[str] = []
    conflicts: list[str] = []
    errors: list[str] = []
    deploy_required: bool = False
