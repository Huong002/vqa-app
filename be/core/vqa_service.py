"""VQA service abstraction layer.

The abstract ``VQAService`` defines the interface.  Swap in a real model
(e.g. HuggingFace, OpenAI, local ONNX) by implementing the same contract.
"""

from __future__ import annotations

import abc
import random
import string
from pathlib import Path

from PIL import Image

from core.config import settings


class VQAService(abc.ABC):
    """Abstract VQA model interface.

    All image properties (width, height) are extracted by the caller so the
    concrete model only needs to answer questions about an already-loaded image.
    """

    @abc.abstractmethod
    async def answer(
        self, image: Image.Image, question: str
    ) -> tuple[str, float | None]:
        """Return ``(answer_text, confidence_or_None)`` for *question* about *image*."""
        ...

    @abc.abstractmethod
    async def initialize(self) -> None:
        """One-time startup (load weights, connect to API, …)."""
        ...

    @abc.abstractmethod
    async def shutdown(self) -> None:
        """Cleanup (free GPU memory, close sessions, …)."""
        ...


# ── Mock implementation ─────────────────────────────────────────────────────


class MockVQAService(VQAService):
    """Returns canned answers.

    Remove/replace when a real model is plugged in.
    """

    # Some thematic responses to avoid fully random gibberish
    _THEMES = {
        "color": "The dominant color in this image appears to be a warm shade of amber-orange.",
        "object": "I can see several objects including what appears to be a vehicle and some trees in the background.",
        "people": "There are people visible in this image. They appear to be engaged in an outdoor activity.",
        "count": "I count approximately three distinct objects matching your description.",
        "default": "Based on the image content, I can provide an analysis. The image contains visual elements that suggest an outdoor scene with natural lighting.",
    }

    async def initialize(self) -> None:
        pass  # nothing to load for mock

    async def shutdown(self) -> None:
        pass

    async def answer(
        self, image: Image.Image, question: str
    ) -> tuple[str, float | None]:
        q = question.lower()

        # Rough keyword-based "routing" for demo purposes
        if any(w in q for w in ("color", "colour", "shade")):
            text = self._THEMES["color"]
        elif any(w in q for w in ("who", "person", "people", "human")):
            text = self._THEMES["people"]
        elif any(w in q for w in ("how many", "count", "number of")):
            text = self._THEMES["count"]
        elif any(w in q for w in ("what", "object", "thing")):
            text = self._THEMES["object"]
        else:
            text = self._THEMES["default"]

        # Fake confidence — in production this comes from logits / softmax
        confidence = round(random.uniform(0.65, 0.95), 4)

        # Simulate slight processing latency
        import asyncio

        await asyncio.sleep(0.3)

        return f"{text} (Image size: {image.size[0]}×{image.size[1]} px)", confidence


# ── Singleton ───────────────────────────────────────────────────────────────

_service: VQAService | None = None


def get_service() -> VQAService:
    """Return the application-wide VQA service instance."""
    global _service
    if _service is None:
        from core.yolo_service import YOLOVQAService

        model_path = Path(settings.yolo_model_path)
        if model_path.exists():
            _service = YOLOVQAService(str(model_path))
        else:
            _service = MockVQAService()
    return _service


async def init_service() -> None:
    """Called once at startup."""
    svc = get_service()
    await svc.initialize()


async def close_service() -> None:
    """Called once at shutdown."""
    svc = get_service()
    await svc.shutdown()


# ── Helpers ─────────────────────────────────────────────────────────────────


def _random_id(length: int = 12) -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))
