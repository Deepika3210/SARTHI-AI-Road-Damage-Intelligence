from pathlib import Path
from typing import Dict, Optional
import uuid

from backend.app.core.config import BASE_DIR, get_settings
from backend.app.core.logging_config import logger

settings = get_settings()


class StorageService:
    """Local filesystem storage by default, with optional S3 integration hook."""

    def __init__(self) -> None:
        self.raw_dir = settings.upload_path / "raw"
        self.annotated_dir = settings.upload_path / "annotated"
        self.reports_dir = settings.reports_path
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.annotated_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def save_raw_image(self, content: bytes, original_filename: str) -> Dict[str, str]:
        ext = Path(original_filename or "image.jpg").suffix.lower()
        if ext not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
            ext = ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        dest = self.raw_dir / filename
        dest.write_bytes(content)

        rel_path = dest.relative_to(BASE_DIR).as_posix()
        s3_url = self._maybe_upload_to_s3(dest, f"uploads/raw/{filename}")

        return {
            "filename": filename,
            "absolute_path": str(dest),
            "relative_path": rel_path,
            "url": s3_url or f"/uploads/raw/{filename}",
            "provider": "s3" if s3_url else "local",
        }

    def save_annotated_image(self, content: bytes, base_name: Optional[str] = None) -> Dict[str, str]:
        stem = Path(base_name).stem if base_name else uuid.uuid4().hex
        filename = f"{stem}_annotated.jpg"
        dest = self.annotated_dir / filename
        dest.write_bytes(content)

        rel_path = dest.relative_to(BASE_DIR).as_posix()
        s3_url = self._maybe_upload_to_s3(dest, f"uploads/annotated/{filename}")

        return {
            "filename": filename,
            "absolute_path": str(dest),
            "relative_path": rel_path,
            "url": s3_url or f"/uploads/annotated/{filename}",
            "provider": "s3" if s3_url else "local",
        }

    def _maybe_upload_to_s3(self, local_path: Path, object_key: str) -> Optional[str]:
        """Optional S3 integration module: inactive unless STORAGE_MODE=s3 and credentials are provided."""
        if settings.STORAGE_MODE.lower() != "s3":
            return None
        if not (settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY and settings.S3_BUCKET_NAME):
            logger.warning("STORAGE_MODE=s3 requested but AWS credentials/bucket not configured; using local storage.")
            return None
        try:
            import boto3  # type: ignore

            client = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
            client.upload_file(str(local_path), settings.S3_BUCKET_NAME, object_key)
            return f"https://{settings.S3_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/{object_key}"
        except Exception as exc:
            logger.warning("Optional S3 upload failed (%s); keeping local path.", exc)
            return None


storage_service = StorageService()

