from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application-wide settings loaded from env vars or defaults."""

    app_name: str = "FTD FDM Stage Runner"
    app_version: str = "1.0.0"

    # Backend server
    host: str = "127.0.0.1"
    port: int = 8000

    # Directories (relative to backend/)
    log_dir: str = "logs"
    response_dir: str = "responses"
    default_config_path: str = "stage4.yaml"

    # FDM defaults
    fdm_timeout_seconds: int = 30
    fdm_ssl_verify: bool = False
    fdm_api_prefix: str = "/api/fdm/latest"

    # Deploy polling
    deploy_poll_interval_seconds: int = 5
    deploy_poll_max_attempts: int = 60

    class Config:
        env_prefix = "FTD_"

    @property
    def log_path(self) -> Path:
        return Path(self.log_dir)

    @property
    def response_path(self) -> Path:
        return Path(self.response_dir)


settings = Settings()
