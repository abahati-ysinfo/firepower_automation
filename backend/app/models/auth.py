from pydantic import BaseModel


class LoginRequest(BaseModel):
    base_url: str
    username: str
    password: str
    ssl_verify: bool = False
    timeout_seconds: int = 30


class SessionStatus(BaseModel):
    status: str
    base_url: str | None = None
    username: str | None = None
    connected_at: str | None = None


class SessionHistoryItem(BaseModel):
    base_url: str
    username: str
    connected_at: str
    disconnected_at: str | None = None
    status: str
