from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "SARTHI AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "sarthi-ai-local-dev-secret-key-please-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    DATABASE_URL: str = "postgresql+psycopg2://sarthi:sarthi_password@localhost:5432/sarthi_db"
    ENABLE_SQLITE_FALLBACK: bool = True
    SQLITE_FALLBACK_URL: str = f"sqlite:///{(BASE_DIR / 'database' / 'sarthi_local.db').as_posix()}"

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "sarthi_ai_metadata"

    STORAGE_MODE: str = "local"
    UPLOAD_DIR: str = "uploads"
    REPORTS_DIR: str = "reports/generated"

    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "ap-south-1"
    S3_BUCKET_NAME: str = ""

    YOLO_MODEL_PATH: str = "models/weights/best.pt"
    YOLO_FALLBACK_MODEL: str = "yolov8n.pt"
    YOLO_CONFIDENCE_THRESHOLD: float = 0.25

    LLM_PROVIDER: str = "openai"
    LLM_API_KEY: str = ""
    LLM_API_BASE: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def reports_path(self) -> Path:
        p = Path(self.REPORTS_DIR)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def yolo_weights_path(self) -> Path:
        p = Path(self.YOLO_MODEL_PATH)
        return p if p.is_absolute() else BASE_DIR / p


@lru_cache
def get_settings() -> Settings:
    return Settings()

