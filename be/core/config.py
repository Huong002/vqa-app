"""Application configuration via environment variables with pydantic-settings."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central config for the VQA backend.

    Values can be overridden via environment variables (e.g. ``VQA_HOST=0.0.0.0``).
    """

  
    host: str = "127.0.0.1"
    port: int = 8000


    cors_origins: list[str] = ["http://localhost:3000"]

 
    max_upload_mb: int = 16
    upload_dir: str = "uploads"

   
    model_endpoint: str = ""
    model_api_key: str = ""

    yolo_model_path: str = str(
        Path(__file__).resolve().parent.parent / "models" / "yolo11n.pt"
    )

    depth_model_name: str = "depth-anything/Depth-Anything-V2-Base-hf"

    scene_graph_path: str = str(
        Path(__file__).resolve().parent.parent / "models" / "scene_graphs.jsonl"
    )

    conceptnet_api_url: str = "https://api.conceptnet.io"

    qwen_model_path: str = str(
        Path(__file__).resolve().parent.parent / "models" / "qwen2.5-0.5b-instruct"
    )
    qwen_model_name: str = "Qwen/Qwen2.5-0.5B-Instruct"

    model_config = {"env_prefix": "VQA_", "env_file": ".env", "extra": "ignore"}


settings = Settings()
