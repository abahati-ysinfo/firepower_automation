"""REST API Workbench — execute arbitrary FDM API calls."""

import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.core import session_manager
from app.core.fdm_client import FDMClientError
from app.models.workbench import WorkbenchRequest, WorkbenchResponse, WorkbenchHistoryItem

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workbench", tags=["workbench"])

# In-memory history of workbench calls
_history: list[WorkbenchHistoryItem] = []


@router.post("/execute")
async def execute(req: WorkbenchRequest) -> WorkbenchResponse:
    """Execute an arbitrary FDM API call."""
    try:
        client = session_manager.get_client()
    except RuntimeError as exc:
        raise HTTPException(401, str(exc)) from exc

    valid_methods = {"GET", "POST", "PUT", "DELETE"}
    method = req.method.upper()
    if method not in valid_methods:
        raise HTTPException(400, f"Invalid method '{method}'. Valid: {valid_methods}")

    start = time.monotonic()

    try:
        result = await client.request(method, req.url_path, req.json_body)
        elapsed = (time.monotonic() - start) * 1000

        response = WorkbenchResponse(
            status_code=result["status_code"],
            headers=result["headers"],
            body=result["body"],
            elapsed_ms=round(elapsed, 2),
        )

        # Record in history
        _history.append(WorkbenchHistoryItem(
            timestamp=datetime.now(timezone.utc).isoformat(),
            method=method,
            url_path=req.url_path,
            status_code=result["status_code"],
            request_body=req.json_body,
            response_body=result["body"],
            elapsed_ms=round(elapsed, 2),
        ))

        return response

    except FDMClientError as exc:
        elapsed = (time.monotonic() - start) * 1000
        _history.append(WorkbenchHistoryItem(
            timestamp=datetime.now(timezone.utc).isoformat(),
            method=method,
            url_path=req.url_path,
            status_code=exc.status_code or 0,
            request_body=req.json_body,
            response_body={"error": str(exc)},
            elapsed_ms=round(elapsed, 2),
        ))
        raise HTTPException(
            502,
            detail={
                "error": str(exc),
                "method": method,
                "url_path": req.url_path,
                "status_code": exc.status_code,
            },
        ) from exc


@router.get("/history")
async def get_history() -> list[dict]:
    """Get workbench call history."""
    return [item.model_dump() for item in _history]
