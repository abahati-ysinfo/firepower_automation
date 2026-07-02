"""Logs API — browse run logs and API request/response history."""

import json
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.core.settings import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("/runs")
async def list_runs() -> dict:
    """List all run log files."""
    log_dir = settings.log_path
    if not log_dir.exists():
        return {"runs": []}

    runs = []
    for log_file in sorted(log_dir.glob("run-*.log"), reverse=True):
        runs.append({
            "filename": log_file.name,
            "size_bytes": log_file.stat().st_size,
            "run_id": log_file.stem.replace("run-", ""),
        })

    return {"runs": runs}


@router.get("/runs/{run_id}")
async def get_run_log(run_id: str) -> dict:
    """Get contents of a specific run log."""
    log_file = settings.log_path / f"run-{run_id}.log"
    if not log_file.exists():
        raise HTTPException(404, f"Run log '{run_id}' not found.")

    content = log_file.read_text(encoding="utf-8")
    return {"run_id": run_id, "content": content}


@router.get("/api-history")
async def get_api_history() -> dict:
    """Get API request/response logs for the current run."""
    log_dir = settings.log_path
    if not log_dir.exists():
        return {"requests": [], "responses": []}

    # Find the latest request/response JSONL files
    req_files = sorted(log_dir.glob("api-requests-*.jsonl"), reverse=True)
    resp_files = sorted(log_dir.glob("api-responses-*.jsonl"), reverse=True)

    requests = []
    if req_files:
        for line in req_files[0].read_text(encoding="utf-8").strip().split("\n"):
            if line:
                try:
                    requests.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    responses = []
    if resp_files:
        for line in resp_files[0].read_text(encoding="utf-8").strip().split("\n"):
            if line:
                try:
                    responses.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    return {"requests": requests, "responses": responses}
