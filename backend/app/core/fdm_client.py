"""FDM REST API client with token management and masked logging."""

import logging
from typing import Any

import httpx

from app.core.logging_config import log_api_request, log_api_response, mask_sensitive
from app.core.settings import settings

logger = logging.getLogger(__name__)


class FDMClientError(Exception):
    """Raised when an FDM API call fails."""

    def __init__(
        self,
        message: str,
        method: str = "",
        url: str = "",
        status_code: int | None = None,
        response_body: Any = None,
    ):
        super().__init__(message)
        self.method = method
        self.url = url
        self.status_code = status_code
        self.response_body = response_body


class FDMClient:
    """Low-level HTTP client for the FDM REST API.

    Handles authentication, token reuse, header injection, SSL config,
    and request/response logging with sensitive-field masking.
    """

    def __init__(
        self,
        base_url: str,
        ssl_verify: bool = False,
        timeout: int = 30,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_prefix = settings.fdm_api_prefix
        self._ssl_verify = ssl_verify
        self._timeout = timeout
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                verify=self._ssl_verify,
                timeout=httpx.Timeout(self._timeout),
            )
        return self._client

    @property
    def is_authenticated(self) -> bool:
        return self._access_token is not None

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers

    def _full_url(self, path: str) -> str:
        """Build full URL. If path starts with /api/ use it directly,
        otherwise prepend the API prefix."""
        if path.startswith("/api/"):
            return f"{self.base_url}{path}"
        if path.startswith("/"):
            return f"{self.base_url}{self.api_prefix}{path}"
        return f"{self.base_url}{self.api_prefix}/{path}"

    async def authenticate(self, username: str, password: str) -> dict:
        """Authenticate to FDM and store the access token in memory."""
        url = f"{self.base_url}{self.api_prefix}/fdm/token"
        payload = {
            "grant_type": "password",
            "username": username,
            "password": password,
        }

        client = await self._get_client()
        log_api_request("POST", url, self._headers(), payload)

        try:
            resp = await client.post(
                url,
                json=payload,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
            )
        except httpx.ConnectError as exc:
            raise FDMClientError(
                f"Cannot connect to FDM at {self.base_url}: {exc}",
                method="POST",
                url=url,
            ) from exc

        log_api_response("POST", url, resp.status_code, mask_sensitive(resp.text))

        if resp.status_code != 200:
            raise FDMClientError(
                f"Authentication failed: HTTP {resp.status_code}",
                method="POST",
                url=url,
                status_code=resp.status_code,
                response_body=resp.text,
            )

        data = resp.json()
        self._access_token = data.get("access_token")
        self._refresh_token = data.get("refresh_token")
        logger.info("Authenticated to FDM at %s", self.base_url)
        return {"status": "authenticated"}

    async def revoke_token(self) -> None:
        """Revoke the current access token and clean up."""
        if self._access_token:
            try:
                url = f"{self.base_url}{self.api_prefix}/fdm/token"
                client = await self._get_client()
                await client.delete(url, headers=self._headers())
            except Exception:
                logger.debug("Token revocation failed (non-critical)")
            finally:
                self._access_token = None
                self._refresh_token = None

    async def request(
        self,
        method: str,
        path: str,
        json_body: dict | None = None,
    ) -> dict[str, Any]:
        """Send an authenticated request to the FDM API.

        Returns a dict with keys: status_code, headers, body.
        Raises FDMClientError on HTTP errors.
        """
        if not self.is_authenticated:
            raise FDMClientError("Not authenticated. Call authenticate() first.")

        url = self._full_url(path)
        headers = self._headers()
        client = await self._get_client()

        log_api_request(method.upper(), url, headers, json_body)

        try:
            resp = await client.request(
                method.upper(),
                url,
                headers=headers,
                json=json_body,
            )
        except httpx.ConnectError as exc:
            raise FDMClientError(
                f"Connection error: {exc}",
                method=method.upper(),
                url=url,
            ) from exc

        try:
            body = resp.json()
        except Exception:
            body = resp.text

        log_api_response(method.upper(), url, resp.status_code, body)

        return {
            "status_code": resp.status_code,
            "headers": dict(resp.headers),
            "body": body,
        }

    async def get(self, path: str) -> Any:
        """GET helper that returns the response body or raises on error."""
        result = await self.request("GET", path)
        if result["status_code"] >= 400:
            raise FDMClientError(
                f"GET {path} failed: HTTP {result['status_code']}",
                method="GET",
                url=path,
                status_code=result["status_code"],
                response_body=result["body"],
            )
        return result["body"]

    async def post(self, path: str, body: dict) -> Any:
        """POST helper that returns the response body or raises on error."""
        result = await self.request("POST", path, body)
        if result["status_code"] >= 400:
            raise FDMClientError(
                f"POST {path} failed: HTTP {result['status_code']}",
                method="POST",
                url=path,
                status_code=result["status_code"],
                response_body=result["body"],
            )
        return result["body"]

    async def put(self, path: str, body: dict) -> Any:
        """PUT helper that returns the response body or raises on error."""
        result = await self.request("PUT", path, body)
        if result["status_code"] >= 400:
            raise FDMClientError(
                f"PUT {path} failed: HTTP {result['status_code']}",
                method="PUT",
                url=path,
                status_code=result["status_code"],
                response_body=result["body"],
            )
        return result["body"]

    async def delete(self, path: str) -> Any:
        """DELETE helper that returns the response body or raises on error."""
        result = await self.request("DELETE", path)
        if result["status_code"] >= 400:
            raise FDMClientError(
                f"DELETE {path} failed: HTTP {result['status_code']}",
                method="DELETE",
                url=path,
                status_code=result["status_code"],
                response_body=result["body"],
            )
        return result["body"]

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
