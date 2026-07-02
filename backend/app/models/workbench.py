from typing import Any

from pydantic import BaseModel


class WorkbenchRequest(BaseModel):
    method: str  # GET, POST, PUT, DELETE
    url_path: str  # e.g. /api/fdm/latest/object/networks
    json_body: dict[str, Any] | None = None


class WorkbenchResponse(BaseModel):
    status_code: int
    headers: dict[str, str] = {}
    body: Any = None
    elapsed_ms: float = 0.0


class WorkbenchHistoryItem(BaseModel):
    timestamp: str
    method: str
    url_path: str
    status_code: int
    request_body: dict[str, Any] | None = None
    response_body: Any = None
    elapsed_ms: float = 0.0
