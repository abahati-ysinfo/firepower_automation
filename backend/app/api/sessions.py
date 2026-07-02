"""Session management API: login, logout, status, history."""

from fastapi import APIRouter, HTTPException

from app.core import session_manager
from app.core.fdm_client import FDMClientError
from app.models.auth import LoginRequest, SessionStatus

router = APIRouter(prefix="/session", tags=["session"])


@router.post("/login")
async def login(req: LoginRequest) -> dict:
    """Authenticate to FDM and establish a session."""
    try:
        result = await session_manager.login(
            base_url=req.base_url,
            username=req.username,
            password=req.password,
            ssl_verify=req.ssl_verify,
            timeout=req.timeout_seconds,
        )
        return result
    except FDMClientError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": str(exc),
                "method": exc.method,
                "url": exc.url,
                "status_code": exc.status_code,
                "response_body": exc.response_body,
                "suggestion": "Check firewall IP, credentials, and network connectivity.",
            },
        ) from exc


@router.get("/status")
async def status() -> dict:
    """Get current session status."""
    return session_manager.get_status()


@router.post("/logout")
async def logout() -> dict:
    """Disconnect from FDM."""
    return await session_manager.logout()


@router.get("/history")
async def history() -> list[dict]:
    """Get session history."""
    return session_manager.get_history()
