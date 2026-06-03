"""App configuration."""
from __future__ import annotations

import os
from pathlib import Path


class Settings:
    PROJECT_NAME: str = "CloudCost AI"
    VERSION: str = "0.1.0"
    API_PREFIX: str = "/api/v1"

    ROOT_DIR: Path = Path(__file__).resolve().parents[3]
    DATA_DIR: Path = ROOT_DIR / "data"
    CUR_SAMPLE_PATH: Path = DATA_DIR / "samples" / "aws_cur_sample.csv"
    MODEL_PATH: Path = ROOT_DIR / "backend" / "app" / "ml" / "artifacts" / "forecaster.joblib"

    MLFLOW_TRACKING_URI: str = os.getenv("MLFLOW_TRACKING_URI", "file:./mlflow")

    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ]


settings = Settings()
