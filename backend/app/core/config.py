from functools import lru_cache
from typing import Any, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # MyDoc API (official limit: max 1 request per 2 seconds)
    mydoc_api_base_url: str = "https://api.my-doc.kz/api"
    mydoc_api_token: str = ""
    mydoc_rate_limit_interval_sec: float = 2.0
    mydoc_request_timeout_sec: float = 20.0
    mydoc_cache_ttl_sec: int = 300

    # Server & Security
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_allow_origins: str = "http://localhost:8081,http://localhost:19006,http://localhost:3000,http://127.0.0.1:8081"
    session_ttl_sec: int = 86400
    session_secret: str = ""

    # Demo Auth (official auth API not yet available in MyDoc v1.1)
    demo_auth_enabled: bool = True
    demo_patient_phone: str = "+77777888888"
    demo_patient_password: str = "demo-patient-pass"
    demo_patient_name: str = "Айгерим Нурланова"
    demo_patient_id: Optional[int] = None

    demo_doctor_phone: str = "+77015551234"
    demo_doctor_password: str = "demo-doctor-pass"
    demo_doctor_name: str = "Врач-терапевт (Demo)"
    demo_doctor_id: Optional[int] = None

    # Local demo storage (Smart Visit & local draft protocols only)
    local_storage_dir: str = "./data"

    @field_validator("demo_patient_id", "demo_doctor_id", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: Any) -> Any:
        if v == "" or v is None:
            return None
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        if self.cors_allow_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.strip().lower() in {"prod", "production"}

    @property
    def has_mydoc_token(self) -> bool:
        tok = self.mydoc_api_token.strip()
        return bool(tok) and tok != "replace-with-your-mydoc-subscriber-token"


@lru_cache
def get_settings() -> Settings:
    return Settings()
