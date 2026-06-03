from __future__ import annotations

import logging

from PIL import Image

from core.config import settings

logger = logging.getLogger("vqa.depth")


class DepthService:
    """Depth map estimation via Depth-Anything-V2 on HuggingFace ``transformers``.

    The model pipeline is lazy-loaded on ``initialize()`` so the app boots
    quickly and the ~800 MB download happens at first real use.
    """

    def __init__(self, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.depth_model_name
        self._pipe = None

    async def initialize(self) -> None:
        logger.info("--- Đang bắt đầu tải mô hình Depth-Anything-V2 ---")
        from transformers import pipeline

        logger.warning(
            "DepthService: Nếu đây là lần đầu, hệ thống sẽ tải ~800MB "
            "từ Hugging Face, vui lòng chờ..."
        )
        logger.info("DepthService: Đang khởi tạo pipeline depth-estimation...")
        self._pipe = pipeline(
            "depth-estimation",
            model=self._model_name,
        )
        logger.info("--- Depth-Anything-V2 ĐÃ SẴN SÀNG ---")

    async def shutdown(self) -> None:
        self._pipe = None

    @property
    def ready(self) -> bool:
        return self._pipe is not None

    async def estimate(self, image: Image.Image) -> tuple[float, float, float]:
        """Return ``(avg_depth, min_depth, max_depth)`` normalised to [0, 1]."""
        if self._pipe is None:
            return (0.0, 0.0, 0.0)

        result = self._pipe(image)
        depth_map: Image.Image = result["depth"]
        import numpy as np

        arr = np.array(depth_map, dtype=np.float32)
        if arr.max() > 1.0:
            arr = arr / 255.0

        return (float(arr.mean()), float(arr.min()), float(arr.max()))
