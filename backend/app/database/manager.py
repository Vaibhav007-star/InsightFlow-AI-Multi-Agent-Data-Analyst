"""Database connection manager, multi-format data ingestion (CSV, Excel, SQLite), and read-only execution."""
import hashlib
import os
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from app.core.config import settings

SAFE_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".db", ".sqlite", ".sqlite3"}


class DataIngestionError(Exception):
    """Raised when an uploaded file or dataset is invalid, malformed, or violates security limits."""


def sanitize_identifier(raw: str) -> str:
    """Convert raw sheet or filename into a safe SQL identifier."""
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "_", raw.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"tbl_{cleaned}"
    return cleaned[:60]


class DatabaseManager:
    """Manages available datasets, safe SQLite staging for FUSE/POSIX portability, and read-only SQL execution."""

    def __init__(self) -> None:
        self._datasets: Dict[str, Dict[str, Any]] = {}
        self._temp_dir = Path(tempfile.gettempdir()) / "insightflow_dbs"
        self._temp_dir.mkdir(parents=True, exist_ok=True)
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        self._register_default_datasets()

    def _stage_sqlite_to_temp(self, source_db: Path, dataset_id: str) -> Path:
        """
        Copy a SQLite database file to local temp directory so both read-only URI locks
        and schema inspections operate without FUSE locking issues.
        """
        staged = self._temp_dir / f"{dataset_id}.db"
        if source_db.exists():
            if not staged.exists() or source_db.stat().st_mtime > staged.stat().st_mtime:
                shutil.copy2(source_db, staged)
        return staged

    def _register_default_datasets(self) -> None:
        default_db = settings.sample_data_dir / "insightflow_superstore.db"
        if default_db.exists():
            staged = self._stage_sqlite_to_temp(default_db, "kaggle_superstore")
            self._datasets["kaggle_superstore"] = {
                "dataset_id": "kaggle_superstore",
                "name": "Kaggle Superstore Retail & Marketing (Multi-Table SQLite)",
                "source_type": "sqlite",
                "source_url": "https://www.kaggle.com/datasets/vivek468/superstore-dataset-final",
                "file_path": str(default_db),
                "runtime_db_path": str(staged),
                "description": (
                    "Multi-table retail analytics dataset based on the Kaggle Superstore Dataset "
                    "(orders, customers, products, regional_marketing, superstore_sales) across 2024-2025."
                ),
            }

        extra_real_datasets = [
            {
                "dataset_id": "real_us_superstore",
                "filename": "real_us_superstore.db",
                "name": "US Superstore Retail (Real 10,800-Row Dataset)",
                "source_url": "https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv",
                "description": (
                    "Real-world US Superstore order transactions (10,800 rows) across regions, states, "
                    "categories, sub-categories, customer segments, discounts, sales, and profit."
                ),
            },
            {
                "dataset_id": "real_aapl_financials",
                "filename": "real_aapl_financials.db",
                "name": "Apple (AAPL) Market & Volume Financials (Real Dataset)",
                "source_url": "https://raw.githubusercontent.com/plotly/datasets/master/finance-charts-apple.csv",
                "description": (
                    "Real historical Apple Inc. (AAPL) daily OHLCV stock market data (506 trading days) "
                    "with moving averages, Bollinger bands, and trading direction."
                ),
            },
            {
                "dataset_id": "real_global_gapminder",
                "filename": "real_global_gapminder.db",
                "name": "Global Economy & Life Expectancy — Gapminder (Real Dataset)",
                "source_url": "https://raw.githubusercontent.com/plotly/datasets/master/gapminderDataFiveYear.csv",
                "description": (
                    "Real Gapminder socio-economic indicators (1,704 rows) covering 142 countries across "
                    "5 continents: population, life expectancy, GDP per capita, and total GDP."
                ),
            },
        ]

        for ds in extra_real_datasets:
            db_file = settings.sample_data_dir / ds["filename"]
            if db_file.exists():
                staged = self._stage_sqlite_to_temp(db_file, ds["dataset_id"])
                self._datasets[ds["dataset_id"]] = {
                    "dataset_id": ds["dataset_id"],
                    "name": ds["name"],
                    "source_type": "sqlite",
                    "source_url": ds["source_url"],
                    "file_path": str(db_file),
                    "runtime_db_path": str(staged),
                    "description": ds["description"],
                }

    def list_datasets(self) -> List[Dict[str, Any]]:
        return [
            {
                "dataset_id": d["dataset_id"],
                "name": d["name"],
                "source_type": d["source_type"],
                "source_url": d.get("source_url", ""),
                "description": d.get("description", ""),
            }
            for d in self._datasets.values()
        ]

    def get_dataset(self, dataset_id: str) -> Dict[str, Any]:
        if dataset_id not in self._datasets:
            raise DataIngestionError(f"Dataset '{dataset_id}' not found. Available: {list(self._datasets.keys())}")
        return self._datasets[dataset_id]

    def get_readonly_connection(self, dataset_id: str, timeout_seconds: float = 5.0) -> sqlite3.Connection:
        """Return a strictly read-only SQLite connection (`mode=ro`) with `query_only = ON`."""
        ds = self.get_dataset(dataset_id)
        db_path = Path(ds["runtime_db_path"])
        if not db_path.exists():
            raise DataIngestionError(f"Database file for '{dataset_id}' is missing.")
        uri = f"file:{db_path.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=timeout_seconds, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON;")
        return conn

    def ingest_uploaded_file(
        self,
        filename: str,
        file_bytes: bytes,
        custom_dataset_id: Optional[str] = None,
        max_upload_mb: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Validate and ingest an uploaded CSV, Excel (.xlsx), or SQLite (.db/.sqlite) file
        into an isolated SQLite database for querying.
        """
        if not filename or not filename.strip():
            raise DataIngestionError("Uploaded filename cannot be empty.")

        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise DataIngestionError(
                f"Unsupported file format '{ext}'. Supported formats: CSV (.csv), Excel (.xlsx), SQLite (.db, .sqlite)."
            )

        max_bytes = (max_upload_mb or settings.max_upload_mb) * 1024 * 1024
        if len(file_bytes) == 0:
            raise DataIngestionError("Uploaded file is empty (0 bytes).")
        if len(file_bytes) > max_bytes:
            raise DataIngestionError(
                f"Uploaded file size ({len(file_bytes) / (1024 * 1024):.2f} MB) exceeds limit of {max_upload_mb or settings.max_upload_mb} MB."
            )

        base_stem = sanitize_identifier(Path(filename).stem)
        short_hash = hashlib.sha256(file_bytes[:4096] + filename.encode()).hexdigest()[:6]
        dataset_id = custom_dataset_id or f"{base_stem}_{short_hash}"

        saved_upload_path = settings.upload_dir / f"{dataset_id}{ext}"
        saved_upload_path.write_bytes(file_bytes)

        runtime_db_path = self._temp_dir / f"{dataset_id}.db"
        if runtime_db_path.exists():
            runtime_db_path.unlink()

        if ext in {".db", ".sqlite", ".sqlite3"}:
            # Verify SQLite header magic bytes
            if not file_bytes.startswith(b"SQLite format 3\x00"):
                saved_upload_path.unlink(missing_ok=True)
                raise DataIngestionError("Invalid SQLite database file header.")
            runtime_db_path.write_bytes(file_bytes)
            # Check that at least one non-empty table exists
            conn = sqlite3.connect(str(runtime_db_path))
            tables = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            ]
            conn.close()
            if not tables:
                raise DataIngestionError("Uploaded SQLite database contains no user tables.")
            source_type = "sqlite"
        elif ext == ".csv":
            try:
                df = pd.read_csv(saved_upload_path)
            except Exception as exc:
                saved_upload_path.unlink(missing_ok=True)
                raise DataIngestionError(f"Failed to parse CSV file: {exc}") from exc

            if df.empty or len(df.columns) == 0:
                saved_upload_path.unlink(missing_ok=True)
                raise DataIngestionError("Uploaded CSV dataset contains zero rows or columns.")

            df = self._clean_dataframe(df)
            conn = sqlite3.connect(str(runtime_db_path))
            table_name = sanitize_identifier(Path(filename).stem)
            df.to_sql(table_name, conn, if_exists="replace", index=False)
            conn.commit()
            conn.close()
            source_type = "csv"
        elif ext in {".xlsx", ".xls"}:
            try:
                sheets = pd.read_excel(saved_upload_path, sheet_name=None, engine="openpyxl")
            except Exception as exc:
                saved_upload_path.unlink(missing_ok=True)
                raise DataIngestionError(f"Failed to parse Excel workbook: {exc}") from exc

            non_empty_sheets = {k: v for k, v in sheets.items() if not v.empty and len(v.columns) > 0}
            if not non_empty_sheets:
                saved_upload_path.unlink(missing_ok=True)
                raise DataIngestionError("Uploaded Excel workbook contains no non-empty sheets.")

            conn = sqlite3.connect(str(runtime_db_path))
            for sheet_name, sdf in non_empty_sheets.items():
                cleaned_df = self._clean_dataframe(sdf)
                tbl_name = sanitize_identifier(sheet_name)
                cleaned_df.to_sql(tbl_name, conn, if_exists="replace", index=False)
            conn.commit()
            conn.close()
            source_type = "excel"
        else:
            raise DataIngestionError(f"Unsupported extension: {ext}")

        # Persist DB copy in sample_data/uploads
        persisted_db = settings.upload_dir / f"{dataset_id}_ingested.db"
        shutil.copy2(runtime_db_path, persisted_db)

        ds_info = {
            "dataset_id": dataset_id,
            "name": f"Uploaded: {filename}",
            "source_type": source_type,
            "source_url": "",
            "file_path": str(persisted_db),
            "runtime_db_path": str(runtime_db_path),
            "description": f"User-uploaded {source_type.upper()} dataset ({filename})",
        }
        self._datasets[dataset_id] = ds_info
        return ds_info

    @staticmethod
    def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """Normalize column names and safely coerce numerical/date strings."""
        cleaned = df.copy()
        cleaned.columns = [sanitize_identifier(str(c)) for c in cleaned.columns]
        for col in cleaned.columns:
            if cleaned[col].dtype == object:
                # Attempt numeric conversion if mostly numeric currency/percent strings
                sample = cleaned[col].dropna().astype(str).head(50)
                if len(sample) > 0 and sample.str.match(r"^\$?-?\d+(\.\d+)?$").mean() > 0.8:
                    cleaned[col] = (
                        cleaned[col].astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False)
                    )
                    cleaned[col] = pd.to_numeric(cleaned[col], errors="ignore")
        return cleaned


db_manager = DatabaseManager()
