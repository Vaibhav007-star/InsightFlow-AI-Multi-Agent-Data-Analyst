"""Configuration and environment management for InsightFlow AI."""
import os
from dataclasses import dataclass, field
from pathlib import Path

import tempfile

def _find_sample_data_dir() -> Path:
    candidates = [
        Path(__file__).resolve().parents[3] / "sample_data",
        Path(__file__).resolve().parents[2] / "sample_data",
        Path.cwd() / "sample_data",
        Path("/var/task/sample_data"),
    ]
    for c in candidates:
        if (c / "insightflow_superstore.db").exists():
            return c
    return candidates[0]

def _resolve_upload_dir(sample_dir: Path) -> Path:
    target = sample_dir / "uploads"
    try:
        target.mkdir(parents=True, exist_ok=True)
        test_file = target / ".write_test"
        test_file.touch()
        test_file.unlink()
        return target
    except (OSError, PermissionError):
        tmp_dir = Path(tempfile.gettempdir()) / "insightflow_uploads"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        return tmp_dir

SAMPLE_DATA_DIR = _find_sample_data_dir()
DEFAULT_SAMPLE_DB = SAMPLE_DATA_DIR / "insightflow_superstore.db"
UPLOAD_STORAGE_DIR = _resolve_upload_dir(SAMPLE_DATA_DIR)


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
    sample_data_dir: Path = field(default_factory=lambda: SAMPLE_DATA_DIR)
    upload_dir: Path = field(default_factory=lambda: UPLOAD_STORAGE_DIR)

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key) and not self.local_only_mode


settings = Settings()
