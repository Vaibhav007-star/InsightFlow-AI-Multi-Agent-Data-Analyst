"""Configuration and environment management for InsightFlow AI."""
import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_PROJECT_DIR = Path(__file__).resolve().parents[3]
DEFAULT_SAMPLE_DB = BASE_PROJECT_DIR / "sample_data" / "insightflow_superstore.db"
UPLOAD_STORAGE_DIR = BASE_PROJECT_DIR / "sample_data" / "uploads"


@dataclass
class Settings:
    app_name: str = "InsightFlow AI — Multi-Agent Data Analyst"
    version: str = "1.0.0"
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip())
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip())
    local_only_mode: bool = field(
        default_factory=lambda: os.getenv("LOCAL_ONLY_MODE", "false").lower() in ("1", "true", "yes")
    )
    max_query_rows: int = field(default_factory=lambda: int(os.getenv("MAX_QUERY_ROWS", "500")))
    query_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("QUERY_TIMEOUT_SECONDS", "5.0"))
    )
    max_upload_mb: int = field(default_factory=lambda: int(os.getenv("MAX_UPLOAD_MB", "25")))
    max_sql_retries: int = field(default_factory=lambda: int(os.getenv("MAX_SQL_RETRIES", "2")))
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_SAMPLE_DB}")
    )
    sample_data_dir: Path = field(default_factory=lambda: BASE_PROJECT_DIR / "sample_data")
    upload_dir: Path = field(default_factory=lambda: UPLOAD_STORAGE_DIR)

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key) and not self.local_only_mode


settings = Settings()
