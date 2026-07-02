"""Deploy service — trigger and poll FDM deployment."""

import asyncio
import json
import logging
from typing import Any

from app.core.fdm_client import FDMClient, FDMClientError
from app.core.settings import settings
from app.models.deploy import DeployStatus

logger = logging.getLogger(__name__)


def _save_deploy_response(filename: str, data: Any) -> None:
    """Save deploy response to responses/ directory."""
    resp_dir = settings.response_path
    resp_dir.mkdir(parents=True, exist_ok=True)
    path = resp_dir / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


async def check_pending_changes(client: FDMClient) -> dict:
    """Check if there are pending changes before deploying."""
    try:
        pending = await client.get("/operational/pendingchanges")
        items = pending if isinstance(pending, list) else (
            pending.get("items", []) if isinstance(pending, dict) else []
        )
        return {
            "has_pending_changes": bool(items),
            "count": len(items),
            "items": items,
        }
    except FDMClientError:
        return {
            "has_pending_changes": False,
            "count": 0,
            "items": [],
            "warning": "Could not check pending changes",
        }


async def deploy(client: FDMClient) -> DeployStatus:
    """Trigger a deployment and poll until complete."""
    try:
        # Trigger deploy
        result = await client.request("POST", "/operational/deploy")
        body = result.get("body", {})
        _save_deploy_response("deploy_request.json", body)

        if result["status_code"] >= 400:
            return DeployStatus(
                status="failed",
                message=f"Deploy request failed: HTTP {result['status_code']}",
                details=body if isinstance(body, dict) else {"raw": body},
            )

        # Extract job/task ID for polling
        job_id = None
        if isinstance(body, dict):
            job_id = body.get("id", body.get("jobId", body.get("taskId")))

        logger.info("Deployment triggered, job_id=%s", job_id)

        # Poll for completion
        poll_interval = settings.deploy_poll_interval_seconds
        max_attempts = settings.deploy_poll_max_attempts

        for attempt in range(max_attempts):
            await asyncio.sleep(poll_interval)

            try:
                status_data = await client.get("/operational/deploy")
                status_items = status_data if isinstance(status_data, list) else (
                    status_data.get("items", [status_data]) if isinstance(status_data, dict) else []
                )

                # Check if deployment is complete
                if isinstance(status_items, list) and status_items:
                    latest = status_items[-1] if isinstance(status_items[-1], dict) else {}
                    state = latest.get("state", latest.get("status", "")).upper()
                    if state in ("DEPLOYED", "SUCCEEDED", "COMPLETED", "SUCCESS"):
                        _save_deploy_response("deploy_status.json", status_data)
                        return DeployStatus(
                            status="deployed",
                            job_id=str(job_id) if job_id else None,
                            message="Deployment completed successfully.",
                            details=latest,
                        )
                    elif state in ("FAILED", "ERROR"):
                        _save_deploy_response("deploy_status.json", status_data)
                        return DeployStatus(
                            status="failed",
                            job_id=str(job_id) if job_id else None,
                            message=f"Deployment failed: {latest.get('message', state)}",
                            details=latest,
                        )
                elif isinstance(status_data, dict):
                    state = status_data.get("state", status_data.get("status", "")).upper()
                    if state in ("DEPLOYED", "SUCCEEDED", "COMPLETED", "SUCCESS"):
                        _save_deploy_response("deploy_status.json", status_data)
                        return DeployStatus(
                            status="deployed",
                            job_id=str(job_id) if job_id else None,
                            message="Deployment completed successfully.",
                            details=status_data,
                        )

                logger.debug("Deploy poll %d/%d — still in progress", attempt + 1, max_attempts)

            except FDMClientError as exc:
                logger.warning("Deploy poll error: %s", exc)

        return DeployStatus(
            status="timeout",
            job_id=str(job_id) if job_id else None,
            message=f"Deployment did not complete within {max_attempts * poll_interval}s.",
        )

    except FDMClientError as exc:
        return DeployStatus(
            status="failed",
            message=f"Deploy trigger failed: {exc}",
            details={"error": str(exc)},
        )
