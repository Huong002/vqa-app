from __future__ import annotations

import logging
from pathlib import Path
from typing import Sequence

from PIL import Image

from core.config import settings
from core.spatial_service import DetectedObject

logger = logging.getLogger("vqa.yolo")


class YOLODetector:
    """Wraps Ultralytics YOLO11n for object detection.

    Returns a list of ``DetectedObject`` instances usable downstream by
    the spatial-relation and prompt-building pipeline.
    """

    def __init__(self, model_path: str | Path | None = None) -> None:
        self._model_path = Path(model_path or settings.yolo_model_path)
        self._model = None

    async def initialize(self) -> None:
        logger.info("--- Đang bắt đầu tải mô hình YOLO ---")
        from ultralytics import YOLO

        logger.info("YOLO: Đã khởi tạo class, đang load weights từ ổ cứng...")
        self._model = YOLO(str(self._model_path))
        logger.info("YOLO: Đã load weights thành công, đang chạy warm-up inference...")
        # Warm up with a dummy image
        dummy = Image.new("RGB", (640, 640))
        self._model(dummy, verbose=False)
        logger.info("--- YOLO ĐÃ SẴN SÀNG ---")

    async def shutdown(self) -> None:
        self._model = None

    @property
    def ready(self) -> bool:
        return self._model is not None

    async def detect(
        self, image: Image.Image, conf_threshold: float = 0.25
    ) -> tuple[list[DetectedObject], int, int]:
        """Run YOLO inference and return detected objects + image dimensions."""
        if self._model is None:
            return [], image.width, image.height

        results = self._model(image, verbose=False)
        boxes = results[0].boxes
        names = results[0].names
        img_w, img_h = image.width, image.height

        if boxes is None or boxes.cls is None:
            return [], img_w, img_h

        objects: list[DetectedObject] = []
        cls_ids = boxes.cls.tolist()
        xyxy = boxes.xyxy.tolist() if hasattr(boxes, "xyxy") else []
        confs = boxes.conf.tolist() if hasattr(boxes, "conf") else []

        for cls_id, (x1, y1, x2, y2), conf in zip(cls_ids, xyxy, confs):
            if conf < conf_threshold:
                continue
            objects.append(
                DetectedObject(
                    label=names[int(cls_id)],
                    confidence=float(conf),
                    x1=float(x1),
                    y1=float(y1),
                    x2=float(x2),
                    y2=float(y2),
                )
            )

        return objects, img_w, img_h
