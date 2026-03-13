"""
FocusPulse — Application Configuration (Pydantic Settings)
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    frontend_url: str = "http://localhost:3000"

    # Database
    database_url: str = "sqlite+aiosqlite:///./focuspulse.db"

    # Focus Scoring
    focus_score_interval_sec: int = 10
    flow_threshold: float = 0.72
    fatigue_threshold: float = 0.30
    baseline_warmup_minutes: int = 30

    # Slack
    slack_webhook_url: str = ""
    slack_bot_token: str = ""
    slack_gate_enabled: bool = False

    # Google Calendar
    google_calendar_credentials: str = ""
    google_calendar_id: str = "primary"
    calendar_sync_interval_min: int = 15

    # Security
    secret_key: str = "dev-secret-key-change-in-production"

    @property
    def cors_origins(self) -> List[str]:
        return [self.frontend_url, "http://localhost:3000", "http://localhost:3001"]

    # Logging
    log_level: str = "INFO"


settings = Settings()
