from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from PIL import Image

from core.config import settings
from core.vqa_service import VQAService


class YOLOVQAService(VQAService):
    """VQAService using YOLO11n object detection for QA."""

    def __init__(self, model_path: str | Path | None = None) -> None:
        self._model_path = Path(model_path or settings.yolo_model_path)
        self._model = None

    async def initialize(self) -> None:
        from ultralytics import YOLO

        self._model = YOLO(str(self._model_path))
        dummy = Image.new("RGB", (640, 640))
        self._model(dummy, verbose=False)

    async def shutdown(self) -> None:
        self._model = None

    # ── Question routing ────────────────────────────────────────────────

    async def answer(self, image: Image.Image, question: str) -> tuple[str, float | None]:
        if self._model is None:
            return "Model not initialized.", None

        results = self._model(image, verbose=False)
        boxes = results[0].boxes

        obj_counts: Counter[str] = Counter()
        if boxes is not None:
            for cls_id in boxes.cls.tolist():
                name = results[0].names[int(cls_id)]
                obj_counts[name] += 1

        q = question.lower().strip()

        if not obj_counts:
            return "I don't recognize any objects in this image.", 0.5

        return self._route_question(q, obj_counts)

    # ── Question-type handlers ──────────────────────────────────────────

    def _route_question(self, q: str, obj_counts: Counter[str]) -> tuple[str, float | None]:
        if any(w in q for w in ("what object", "what do you see", "what is in", "list", "detect", "what's in")):
            return self._answer_list(obj_counts)
        m = re.search(r"how many (\w[\w\s]*)", q)
        if m:
            return self._answer_count(m.group(1).strip(), obj_counts)
        if any(w in q for w in ("is there", "are there", "do you see", "can you see", "any ")):
            return self._answer_presence(q, obj_counts)
        if any(w in q for w in ("describe", "scene", "tell me about", "overview", "what's happening")):
            return self._answer_describe(obj_counts)
        if any(w in q for w in ("where is", "where are", "location", "position")):
            return self._answer_location(q, obj_counts)
        return self._answer_default(obj_counts)

    def _answer_list(self, obj_counts: Counter[str]) -> tuple[str, float | None]:
        total = sum(obj_counts.values())
        items = ", ".join(
            f"{c} {n}{'s' if c > 1 else ''}"
            for n, c in sorted(obj_counts.items(), key=lambda x: -x[1])
        )
        return f"I detected {total} object{'s' if total != 1 else ''}: {items}.", 0.9

    def _answer_count(self, target: str, obj_counts: Counter[str]) -> tuple[str, float | None]:
        singular = target.rstrip("s")
        count = sum(1 for name in obj_counts if name.lower().startswith(singular))
        label = target if count != 1 else singular
        return f"I found {count} {label}.", round(0.5 + count * 0.08, 2)

    def _answer_presence(self, q: str, obj_counts: Counter[str]) -> tuple[str, float | None]:
        for name in obj_counts:
            if name.lower() in q:
                return f"Yes, I see a {name}.", 0.9
        return "No, I don't see that in this image.", 0.7

    def _answer_describe(self, obj_counts: Counter[str]) -> tuple[str, float | None]:
        items = ", ".join(
            f"{c} {n}{'s' if c > 1 else ''}"
            for n, c in sorted(obj_counts.items(), key=lambda x: -x[1])
        )
        return f"This image contains {items}.", 0.85

    def _answer_location(self, q: str, obj_counts: Counter[str]) -> tuple[str, float | None]:
        for name in obj_counts:
            if name.lower() in q:
                return f"I detected a {name} in the image.", 0.75
        return f"I can see {len(obj_counts)} types of objects but none matching your question.", 0.6

    def _answer_default(self, obj_counts: Counter[str]) -> tuple[str, float | None]:
        main = [n for n, _ in obj_counts.most_common(3)]
        return (
            f"I can see {', '.join(main)}. "
            f"Try asking \"What do you see?\", \"How many ...?\", or \"Is there a ...?\"",
            0.7,
        )
