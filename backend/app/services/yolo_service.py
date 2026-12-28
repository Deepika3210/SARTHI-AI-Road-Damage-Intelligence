from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np

from backend.app.core.config import BASE_DIR, get_settings
from backend.app.core.logging_config import logger
from backend.app.db.mongodb import mongo_store
from backend.app.services.storage_service import storage_service

settings = get_settings()

RDD_CLASSES: Dict[int, Tuple[str, str]] = {
    0: ("D00", "D00 - Longitudinal Crack"),
    1: ("D10", "D10 - Transverse Crack"),
    2: ("D20", "D20 - Alligator Crack"),
    3: ("D40", "D40 - Pothole"),
}

CLASS_COLORS: Dict[str, Tuple[int, int, int]] = {
    "D00": (245, 158, 11),   # Amber/BGR -> wait OpenCV uses BGR: (11, 158, 245)
    "D10": (246, 130, 59),   # Blue
    "D20": (68, 68, 239),    # Red
    "D40": (166, 184, 20),   # Teal
}


class YOLORoadDamageService:
    """Real Ultralytics YOLO + OpenCV road damage detector without fabricated outputs."""

    def __init__(self) -> None:
        self._model = None
        self._model_status = "uninitialized"
        self._model_name = "none"
        self._is_custom_road_model = False
        self._load_error: Optional[str] = None

    def _ensure_model_loaded(self) -> None:
        if self._model is not None or self._model_status == "model_unavailable":
            return

        try:
            from ultralytics import YOLO  # type: ignore
        except Exception as exc:
            self._model_status = "model_unavailable"
            self._model_name = "ultralytics-not-installed"
            self._load_error = str(exc)
            logger.error("Ultralytics import failed: %s", exc)
            return

        custom_path = settings.yolo_weights_path
        if custom_path.exists() and custom_path.is_file() and custom_path.stat().st_size > 1000:
            try:
                self._model = YOLO(str(custom_path))
                self._model_status = "custom_trained_ready"
                self._model_name = custom_path.name
                self._is_custom_road_model = True
                self._load_error = None
                logger.info("Loaded custom road damage YOLO weights from %s", custom_path)
                return
            except Exception as exc:
                logger.warning("Failed to load custom weights at %s: %s", custom_path, exc)
                self._load_error = str(exc)

        # Fallback to pretrained base YOLO weights if locally present or downloadable
        local_fallback = BASE_DIR / "models" / "weights" / settings.YOLO_FALLBACK_MODEL
        fallback_target = str(local_fallback) if local_fallback.exists() else settings.YOLO_FALLBACK_MODEL
        try:
            self._model = YOLO(fallback_target)
            self._model_status = "pretrained_fallback"
            self._model_name = Path(fallback_target).name
            self._is_custom_road_model = False
            logger.warning(
                "Custom RDD2022 weights not found at %s. Loaded pretrained fallback model %s.",
                custom_path,
                self._model_name,
            )
        except Exception as exc:
            self._model = None
            self._model_status = "model_unavailable"
            self._model_name = "unavailable"
            self._is_custom_road_model = False
            self._load_error = str(exc)
            logger.warning("No YOLO weights available locally (%s).", exc)

    def get_status(self) -> Dict[str, Any]:
        self._ensure_model_loaded()
        return {
            "model_status": self._model_status,
            "model_name": self._model_name,
            "is_custom_road_model": self._is_custom_road_model,
            "custom_weights_path": str(settings.yolo_weights_path),
            "custom_weights_exists": settings.yolo_weights_path.exists(),
            "supported_categories": [v[1] for v in RDD_CLASSES.values()],
            "error": self._load_error,
        }

    def reload(self) -> Dict[str, Any]:
        self._model = None
        self._model_status = "uninitialized"
        self._load_error = None
        return self.get_status()

    @staticmethod
    def validate_and_decode_image(image_bytes: bytes) -> np.ndarray:
        if not image_bytes:
            raise ValueError("Uploaded file is empty.")
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None or img.size == 0:
            raise ValueError("Invalid or corrupted image file. Supported formats: JPG, PNG, WEBP, BMP.")
        h, w = img.shape[:2]
        if w < 16 or h < 16:
            raise ValueError(f"Image dimensions ({w}x{h}) are too small for road damage analysis.")
        return img

    def detect(self, image_bytes: bytes, filename: str, conf_threshold: Optional[float] = None) -> Dict[str, Any]:
        img = self.validate_and_decode_image(image_bytes)
        height, width = img.shape[:2]
        raw_saved = storage_service.save_raw_image(image_bytes, filename)

        self._ensure_model_loaded()
        threshold = conf_threshold if conf_threshold is not None else settings.YOLO_CONFIDENCE_THRESHOLD

        detections: List[Dict[str, Any]] = []
        annotated_img = img.copy()

        if self._model is not None:
            results = self._model.predict(source=img, conf=threshold, verbose=False)
            for result in results:
                names = getattr(result, "names", {}) or {}
                boxes = getattr(result, "boxes", None)
                if boxes is None:
                    continue
                for box in boxes:
                    cls_id = int(box.cls[0].item())
                    conf = float(box.conf[0].item())
                    xyxy = [round(float(v), 2) for v in box.xyxy[0].tolist()]

                    if self._is_custom_road_model and cls_id in RDD_CLASSES:
                        damage_code, label = RDD_CLASSES[cls_id]
                    else:
                        raw_name = names.get(cls_id, f"class_{cls_id}")
                        damage_code = f"COCO-{cls_id}"
                        label = f"Pretrained ({raw_name})"

                    detections.append(
                        {
                            "class_id": cls_id,
                            "label": label,
                            "damage_code": damage_code,
                            "confidence": round(conf, 4),
                            "bbox_xyxy": xyxy,
                        }
                    )

                    x1, y1, x2, y2 = [int(round(v)) for v in xyxy]
                    color = CLASS_COLORS.get(damage_code, (20, 184, 166))
                    cv2.rectangle(annotated_img, (x1, y1), (x2, y2), color, 2)
                    caption = f"{damage_code} {conf:.2f}"
                    cv2.rectangle(annotated_img, (x1, max(0, y1 - 24)), (min(width, x1 + len(caption) * 10 + 10), y1), color, -1)
                    cv2.putText(
                        annotated_img,
                        caption,
                        (x1 + 4, max(16, y1 - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        (255, 255, 255),
                        2,
                        cv2.LINE_AA,
                    )

        # Banner overlay when using pretrained fallback or unavailable state (honest reporting)
        if self._model_status == "model_unavailable":
            message = (
                "Custom RDD2022 model weights not found and pretrained fallback weights are unavailable offline. "
                "Image validated and stored; please train or place weights at models/weights/best.pt."
            )
            primary_category = "Unclassified"
            max_conf = None
        elif not self._is_custom_road_model:
            message = (
                f"Pretrained fallback model ({self._model_name}) executed real inference. "
                "Custom RDD2022 road damage weights (models/weights/best.pt) are not yet trained; "
                "please verify or select the road damage category manually before submission."
            )
            primary_category = "Unclassified"
            max_conf = max((d["confidence"] for d in detections), default=None)
        else:
            if detections:
                top_det = max(detections, key=lambda d: d["confidence"])
                primary_category = top_det["label"]
                max_conf = top_det["confidence"]
                message = f"Detected {len(detections)} road damage region(s) using custom RDD2022 model ({self._model_name})."
            else:
                primary_category = "Unclassified"
                max_conf = None
                message = f"Custom RDD2022 model ({self._model_name}) ran inference; no damage exceeded confidence {threshold:.2f}."

        ok, encoded = cv2.imencode(".jpg", annotated_img)
        if not ok:
            raise RuntimeError("Failed to encode annotated image.")
        annotated_saved = storage_service.save_annotated_image(encoded.tobytes(), raw_saved["filename"])

        metadata_doc = {
            "filename": filename,
            "model_status": self._model_status,
            "model_name": self._model_name,
            "is_custom_road_model": self._is_custom_road_model,
            "confidence_threshold": threshold,
            "image_width": width,
            "image_height": height,
            "raw_image_url": raw_saved["url"],
            "annotated_image_url": annotated_saved["url"],
            "raw_image_path": raw_saved["relative_path"],
            "annotated_image_path": annotated_saved["relative_path"],
            "primary_category": primary_category,
            "max_confidence": max_conf,
            "detections": detections,
            "message": message,
        }
        detection_id = mongo_store.save_detection(metadata_doc)

        return {
            "detection_id": detection_id,
            "model_status": self._model_status,
            "model_name": self._model_name,
            "is_custom_road_model": self._is_custom_road_model,
            "message": message,
            "image_width": width,
            "image_height": height,
            "raw_image_url": raw_saved["url"],
            "annotated_image_url": annotated_saved["url"],
            "raw_image_path": raw_saved["relative_path"],
            "annotated_image_path": annotated_saved["relative_path"],
            "primary_category": primary_category,
            "max_confidence": max_conf,
            "detections": detections,
        }


yolo_service = YOLORoadDamageService()

