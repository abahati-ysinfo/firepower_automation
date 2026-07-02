from typing import Any

from pydantic import BaseModel


class DeployStatus(BaseModel):
    status: str  # "pending" | "deploying" | "deployed" | "failed"
    job_id: str | None = None
    message: str = ""
    details: dict[str, Any] = {}


class PreflightResult(BaseModel):
    """Result of preflight checks before apply."""

    status: str  # "pass" | "warn" | "fail"
    checks: list[dict[str, Any]] = []
    warnings: list[str] = []
    errors: list[str] = []
    pending_changes_exist: bool = False
