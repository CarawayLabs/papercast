from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="PAPERCAST_", env_ignore_empty=True, extra="ignore"
    )

    env: Literal["test", "development", "production"] = "development"
    base_url: str = "http://localhost:8000"
    secret_key: str = "development-only-change-me"  # noqa: S105 - rejected in production
    log_level: str = "INFO"
    bootstrap_admin_email: str | None = None
    cookie_secure: bool = False
    database_url: str = "sqlite:///./papercast.db"
    s3_endpoint_url: str | None = None
    s3_region: str = "us-east-1"
    s3_bucket: str = "papercast-dev"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_force_path_style: bool = True
    email_provider: Literal["console", "smtp"] = "console"
    smtp_host: str | None = None
    smtp_port: int = 1025
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = False
    smtp_from_email: str = "notifications@example.com"
    smtp_from_name: str = "Papercast"
    llm_provider: Literal["fake", "openai"] = "fake"
    openai_api_key: str | None = None
    llm_model_evidence: str = "gpt-5.6-luna"
    llm_model_synthesis: str = "gpt-5.6-terra"
    llm_model_script: str = "gpt-5.6-terra"
    llm_model_verify: str = "gpt-5.6-sol"
    llm_reasoning_effort: str | None = "medium"
    tts_provider: Literal["fake", "openai", "elevenlabs", "azure"] = "fake"
    openai_tts_model: str = "tts-1-hd"
    openai_tts_narrator_voice: str | None = None
    elevenlabs_api_key: str | None = None
    elevenlabs_model: str = "eleven_multilingual_v2"
    elevenlabs_narrator_voice_id: str | None = None
    elevenlabs_panel_researcher_voice_id: str | None = None
    elevenlabs_panel_engineer_voice_id: str | None = None
    elevenlabs_panel_product_manager_voice_id: str | None = None
    elevenlabs_panel_skeptic_voice_id: str | None = None
    max_sources: int = Field(default=10, ge=1, le=10)
    max_upload_bytes: int = 104_857_600
    max_total_pages: int = 500
    min_duration_minutes: int = 5
    max_duration_minutes: int = 90
    default_duration_minutes: int = 45
    job_lease_seconds: int = 900
    max_stage_attempts: int = 3
    worker_max_runtime_seconds: int = 3300
    cost_warning_usd: float | None = None

    @model_validator(mode="after")
    def validate_production(self) -> "Settings":
        if self.env == "production":
            missing: list[str] = []
            if (
                len(self.secret_key) < 32 or self.secret_key == "development-only-change-me"  # noqa: S105
            ):
                missing.append("PAPERCAST_SECRET_KEY (32+ characters)")
            for name in (
                "s3_endpoint_url",
                "s3_access_key_id",
                "s3_secret_access_key",
                "smtp_host",
            ):
                if not getattr(self, name):
                    missing.append(f"PAPERCAST_{name.upper()}")
            if self.llm_provider == "openai" and not self.openai_api_key:
                missing.append("PAPERCAST_OPENAI_API_KEY")
            if self.tts_provider == "elevenlabs" and not self.elevenlabs_api_key:
                missing.append("PAPERCAST_ELEVENLABS_API_KEY")
            if missing:
                raise ValueError("production configuration missing: " + ", ".join(missing))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
