"""Singleton session manager — holds the active FDM connection in memory."""

import logging
from datetime import datetime, timezone
from dataclasses import dataclass, field

from app.core.fdm_client import FDMClient

logger = logging.getLogger(__name__)


@dataclass
class SessionRecord:
    """A record of a past or current FDM session."""

    base_url: str
    username: str
    connected_at: str
    disconnected_at: str | None = None
    status: str = "connected"


@dataclass
class SessionState:
    """Current active session state."""

    client: FDMClient | None = None
    base_url: str = ""
    username: str = ""
    connected_at: str = ""
    history: list[SessionRecord] = field(default_factory=list)

    @property
    def is_connected(self) -> bool:
        return self.client is not None and self.client.is_authenticated


# Module-level singleton
_state = SessionState()


def get_state() -> SessionState:
    return _state


async def login(base_url: str, username: str, password: str, ssl_verify: bool = False, timeout: int = 30) -> dict:
    """Authenticate to FDM and store the session."""
    state = get_state()

    # Disconnect existing session if any
    if state.is_connected:
        await logout()

    client = FDMClient(
        base_url=base_url,
        ssl_verify=ssl_verify,
        timeout=timeout,
    )
    await client.authenticate(username, password)

    now = datetime.now(timezone.utc).isoformat()
    state.client = client
    state.base_url = base_url
    state.username = username
    state.connected_at = now

    record = SessionRecord(
        base_url=base_url,
        username=username,
        connected_at=now,
    )
    state.history.append(record)

    logger.info("Session established to %s as %s", base_url, username)
    return get_status()


async def logout() -> dict:
    """Disconnect from FDM and record in history."""
    state = get_state()
    if state.client:
        await state.client.revoke_token()
        await state.client.close()

    now = datetime.now(timezone.utc).isoformat()

    # Update the last history record
    if state.history and state.history[-1].disconnected_at is None:
        state.history[-1].disconnected_at = now
        state.history[-1].status = "disconnected"

    state.client = None
    state.base_url = ""
    state.username = ""
    state.connected_at = ""

    logger.info("Session disconnected")
    return {"status": "disconnected"}


def get_status() -> dict:
    """Return the current session status."""
    state = get_state()
    if state.is_connected:
        return {
            "status": "connected",
            "base_url": state.base_url,
            "username": state.username,
            "connected_at": state.connected_at,
        }
    return {"status": "disconnected"}


def get_history() -> list[dict]:
    """Return session history."""
    state = get_state()
    return [
        {
            "base_url": r.base_url,
            "username": r.username,
            "connected_at": r.connected_at,
            "disconnected_at": r.disconnected_at,
            "status": r.status,
        }
        for r in state.history
    ]


def get_client() -> FDMClient:
    """Return the active FDM client or raise if not connected."""
    state = get_state()
    if not state.is_connected or state.client is None:
        raise RuntimeError("No active FDM session. Please log in first.")
    return state.client
