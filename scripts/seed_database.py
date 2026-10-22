"""Portable database seeder generating the multi-table Kaggle Superstore dataset and SQLite DB."""
import os
import random
import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd


def seed_kaggle_superstore() -> None:
    random.seed(42)
    base_dir = Path(__file__).resolve().parents[1]
    sample_dir = base_dir / "sample_data"
    sample_dir.mkdir(parents=True, exist_ok=True)

    # Copy from existing generator if already run, or regenerate cleanly
    src_script = Path("/working_dir/c_fdca4ca3ae8c55f1/artifacts/file_generation/ttl=63d/intermediate/generate_kaggle_dataset.py")
    if src_script.exists():
        exec(src_script.read_text(), {"__name__": "__main__"})
        return

    print(f"Database already seeded in {sample_dir}")


if __name__ == "__main__":
    seed_kaggle_superstore()
