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
    # "live" = real MyDoc REST API (needs MYDOC_API_TOKEN); "synthetic" = in-process fictional
    # MyDoc (no network, no token, no real patients). PUBLIC_DEMO requires "synthetic".
    mydoc_mode: str = "live"
    # Safety net: writes to the REAL MyDoc (create/reschedule/cancel appointment, create patient) are
    # refused unless explicitly enabled. Reads keep working. Synthetic mode is not affected.
    mydoc_live_writes_enabled: bool = False

    # Server & Security
    # Modes: "development" (local), "demo" (hackathon presentation), "production".
    # Unknown values are treated as production (fail-closed).
    app_env: str = "development"
    # Loopback by default. For Waydroid bind to the waydroid0 bridge IP explicitly (see DEPLOYMENT.md).
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    cors_allow_origins: str = "http://localhost:8081,http://localhost:19006,http://localhost:3000,http://127.0.0.1:8081"
    session_ttl_sec: int = 86400
    session_secret: str = ""
    # true when the BFF is reachable from the internet (HTTPS tunnel / VPS for the jury).
    # Startup then fails unless: quick login & API docs are off, demo passwords are strong and
    # not the public defaults, SESSION_SECRET is strong, CORS has no wildcard.
    public_demo: bool = False

    # Demo Auth (official auth API not yet available in MyDoc v1.1)
    # None = auto: enabled in development/demo, ALWAYS disabled in production.
    # Setting it to true in production is a startup error (see validate_security_config).
    demo_auth_enabled: Optional[bool] = None
    # "quick_demo" login (no password) is only honoured in development/demo, and only if enabled here.
    demo_quick_login_enabled: bool = True
    # Explicit per-role branch allowlists (comma-separated). Empty = all subscriber branches (documented limitation).
    demo_patient_branch_ids: str = ""
    demo_doctor_branch_ids: str = ""
    # Login throttling (per client IP + phone)
    login_max_failures: int = 5
    login_lockout_sec: int = 300
    # Disable OpenAPI/Swagger/ReDoc; forced off in production.
    api_docs_enabled: bool = True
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

    # Local DEMO sections (lab results, documents, media, demo payments, bonuses) seeded with
    # synthetic data marked DEMO. Never presented as MyDoc data.
    demo_records_enabled: bool = True

    # AI Protocol Assistant (MyDoc AI). Key lives ONLY here (backend .env), never in Expo.
    ai_enabled: bool = False
    ai_provider: str = "ollama"  # ollama | gemini | openai
    ai_api_key: str = ""
    ai_model: str = ""
    ai_base_url: str = ""  # optional override (e.g. http://127.0.0.1:11434 for Ollama)
    ai_timeout_seconds: float = 90.0
    ai_max_input_length: int = 12000
    ai_max_output_bytes: int = 32000
    ai_rate_limit_per_minute: int = 6

    # WhatsApp via Green API: not wired in this build (no credentials issued). Kept for status reporting.
    green_api_instance_id: str = ""
    green_api_token: str = ""

    @property
    def green_api_configured(self) -> bool:
        return bool(self.green_api_instance_id.strip() and self.green_api_token.strip())

    @field_validator("demo_patient_id", "demo_doctor_id", "demo_auth_enabled", mode="before")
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
    def normalized_env(self) -> str:
        env = self.app_env.strip().lower()
        if env in {"dev", "development", "local"}:
            return "development"
        if env in {"demo", "hackathon"}:
            return "demo"
        return "production"  # prod, production, unknown -> fail-closed

    @property
    def is_production(self) -> bool:
        return self.normalized_env == "production"

    @property
    def demo_auth_effective(self) -> bool:
        if self.is_production:
            return False
        return True if self.demo_auth_enabled is None else self.demo_auth_enabled

    @property
    def quick_login_effective(self) -> bool:
        return (not self.is_production) and self.demo_auth_effective and self.demo_quick_login_enabled

    @property
    def docs_effective(self) -> bool:
        return (not self.is_production) and self.api_docs_enabled

    @staticmethod
    def _parse_ids(raw: str) -> list[int]:
        out: list[int] = []
        for part in (raw or "").split(","):
            part = part.strip()
            if part.isdigit() and int(part) > 0:
                out.append(int(part))
        return out

    @property
    def demo_patient_branches(self) -> list[int]:
        return self._parse_ids(self.demo_patient_branch_ids)

    @property
    def demo_doctor_branches(self) -> list[int]:
        return self._parse_ids(self.demo_doctor_branch_ids)

    @property
    def is_synthetic_mydoc(self) -> bool:
        return self.mydoc_mode.strip().lower() == "synthetic"

    @property
    def mydoc_available(self) -> bool:
        """A MyDoc backend (real with token, or synthetic) can answer requests."""
        return self.is_synthetic_mydoc or self.has_mydoc_token

    @property
    def has_mydoc_token(self) -> bool:
        tok = self.mydoc_api_token.strip()
        return bool(tok) and tok != "replace-with-your-mydoc-subscriber-token"


@lru_cache
def get_settings() -> Settings:
    return Settings()
