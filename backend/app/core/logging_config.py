import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

from app.core.settings import settings

_SENSITIVE_KEYS = {"authorization", "access_token", "refresh_token", "password"}
_SENSITIVE_PATTERN = re.compile(
    r"(\"(?:access_token|refresh_token|password|Authorization)\")\s*:\s*\"[^\"]*\"",
    re.IGNORECASE,
)

_run_timestamp: str = ""
_request_log_path: Path | None = None
_response_log_path: Path | None = None


def _current_run_timestamp() -> str:
    global _run_timestamp
    if not _run_timestamp:
        _run_timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return _run_timestamp


def mask_sensitive(data: dict | str) -> dict | str:
    """Recursively mask sensitive keys in a dict or mask patterns in a string."""
    if isinstance(data, str):
        return _SENSITIVE_PATTERN.sub(r'\1: "****"', data)
    if isinstance(data, dict):
        masked = {}
        for key, value in data.items():
            if key.lower() in _SENSITIVE_KEYS:
                masked[key] = "****"
            elif isinstance(value, dict):
                masked[key] = mask_sensitive(value)
            elif isinstance(value, list):
                masked[key] = [
                    mask_sensitive(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                masked[key] = value
        return masked
    return data


def setup_logging() -> None:
    """Configure root logger with file and console handlers."""
    log_dir = settings.log_path
    log_dir.mkdir(parents=True, exist_ok=True)

    ts = _current_run_timestamp()
    log_file = log_dir / f"run-{ts}.log"

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Clear existing handlers
    root_logger.handlers.clear()

    # File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root_logger.addHandler(file_handler)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    )
    root_logger.addHandler(console_handler)


def _ensure_jsonl_paths() -> tuple[Path, Path]:
    """Create JSONL log file paths for this run."""
    global _request_log_path, _response_log_path
    if _request_log_path is None:
        log_dir = settings.log_path
        log_dir.mkdir(parents=True, exist_ok=True)
        ts = _current_run_timestamp()
        _request_log_path = log_dir / f"api-requests-{ts}.jsonl"
        _response_log_path = log_dir / f"api-responses-{ts}.jsonl"
    return _request_log_path, _response_log_path


def log_api_request(method: str, url: str, headers: dict, body: dict | None) -> None:
    """Append a masked API request entry to the JSONL log."""
    req_path, _ = _ensure_jsonl_paths()
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "method": method,
        "url": url,
        "headers": mask_sensitive(headers),
        "body": mask_sensitive(body) if body else None,
    }
    with open(req_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def log_api_response(
    method: str, url: str, status_code: int, body: dict | str | None
) -> None:
    """Append a masked API response entry to the JSONL log."""
    _, resp_path = _ensure_jsonl_paths()
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "method": method,
        "url": url,
        "status_code": status_code,
        "body": mask_sensitive(body) if body else None,
    }
    with open(resp_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
