"""Application configuration via environment variables with pydantic-settings."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central config for the VQA backend.

    Values can be overridden via environment variables (e.g. ``VQA_HOST=0.0.0.0``).
    """

    # ── Server ──────────────────────────────────────────────────────────
    host: str = "127.0.0.1"
    port: int = 8000

    # ── CORS ────────────────────────────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:3000"]

    # ── Upload ──────────────────────────────────────────────────────────
    max_upload_mb: int = 16
    upload_dir: str = "uploads"

    # ── Model ───────────────────────────────────────────────────────────
    # When a real model is integrated, add its API key / model name here.
    model_endpoint: str = ""
    model_api_key: str = ""

    # ── YOLO ────────────────────────────────────────────────────────────
    yolo_model_path: str = str(
        Path(__file__).resolve().parent.parent / "models" / "yolo11n.pt"
    )

    model_config = {"env_prefix": "VQA_", "env_file": ".env", "extra": "ignore"}


settings = Settings()
