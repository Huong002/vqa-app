"""VQA service — three-stage spatial pipeline orchestrator.

Stage 1 – Perception:   YOLO11n object detection
                        Depth-Anything-V2 depth estimation
                        Shapely spatial relations
Stage 2 – Knowledge:    ConceptNet commonsense retrieval
                        Visual Genome scene-graph matching
Stage 3 – Reasoning:    Structured prompt → Qwen2.5-0.5B generation
"""

from __future__ import annotations

import abc
import asyncio
import logging
from pathlib import Path

from PIL import Image

from core.config import settings

logger = logging.getLogger("vqa.service")




class VQAService(abc.ABC):
    """Abstract VQA model interface."""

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




class SpatialVQAService(VQAService):
    """Three-stage VQA: YOLO → Depth → Spatial → Knowledge → Qwen."""

    def __init__(self) -> None:
        from core.yolo_service import YOLODetector

        self._yolo = YOLODetector()
        self._depth = None
        self._conceptnet = None
        self._scene_graph = None
        self._qwen = None


    async def initialize(self) -> None:
        from core.depth_service import DepthService
        from core.conceptnet_client import ConceptNetClient
        from core.scene_graph_store import SceneGraphStore
        from core.qwen_service import QwenService

        logger.info("=" * 50)
        logger.info("BẮT ĐẦU KHỞI TẠO TẤT CẢ MÔ HÌNH AI (song song)")
        logger.info("=" * 50)

        # Tạo instance trước
        self._depth = DepthService()
        self._conceptnet = ConceptNetClient()
        self._scene_graph = SceneGraphStore()
        self._qwen = QwenService()

        # Khởi tạo song song tất cả service
        services = [
            ("YOLO", self._yolo.initialize()),
            ("Depth", self._depth.initialize()),
            ("ConceptNet", self._conceptnet.initialize()),
            ("SceneGraph", self._scene_graph.initialize()),
            ("Qwen", self._qwen.initialize()),
        ]

        await asyncio.gather(*(task for _, task in services))

        logger.info("=" * 50)
        logger.info("TẤT CẢ MÔ HÌNH ĐÃ KHỞI TẠO XONG")
        logger.info("=" * 50)

    async def shutdown(self) -> None:
        await self._yolo.shutdown()
        if self._depth is not None:
            await self._depth.shutdown()
        if self._conceptnet is not None:
            await self._conceptnet.shutdown()
        if self._scene_graph is not None:
            await self._scene_graph.shutdown()
        if self._qwen is not None:
            await self._qwen.shutdown()


    async def perceive(
        self, image: Image.Image
    ) -> tuple[list, list, float | None]:
        """Run perception stage once — YOLO + Depth + Spatial.

        Returns ``(objects, spatial_rels, depth_avg)`` that can be
        passed to :meth:`answer` to avoid redundant model inference
        when answering multiple questions about the same image.
        """
        objects, img_w, img_h = await self._yolo.detect(image)

        depth_avg = None
        if self._depth is not None and self._depth.ready:
            d_avg, _, _ = await self._depth.estimate(image)
            depth_avg = d_avg

        from core.spatial_service import compute_spatial_relations

        spatial_rels = compute_spatial_relations(objects, img_w, img_h)
        return objects, spatial_rels, depth_avg

    async def answer(
        self,
        image: Image.Image,
        question: str,
        objects: list | None = None,
        spatial_rels: list | None = None,
        depth_avg: float | None = None,
    ) -> tuple[str, float | None]:
        if self._qwen is None or not self._qwen.ready:
            return await self._fallback_answer(image, question)

        if objects is None or spatial_rels is None:
            objects, spatial_rels, depth_avg = await self.perceive(image)

        # Stage 2 — Knowledge
        from core.prompt_builder import (
            CommonsenseFact,
            SceneObject,
            SceneRelation,
        )

        scene_objects = [
            SceneObject(
                label=o.label,
                confidence=o.confidence,
                bbox=(o.x1, o.y1, o.x2, o.y2),
                depth_avg=depth_avg or 0.0,
            )
            for o in objects
        ]

        scene_relations = [
            SceneRelation(
                subject=r.subject,
                predicate=r.predicate,
                object=r.object,
                confidence=r.confidence,
            )
            for r in spatial_rels
        ]

        commonsense_facts: list[CommonsenseFact] = []
        if self._conceptnet is not None and objects:
            cn_tasks = [
                self._conceptnet.query(obj.label, limit=5)
                for obj in objects[:3]
            ]
            cn_results = await asyncio.gather(*cn_tasks)
            for facts in cn_results:
                for f in facts:
                    commonsense_facts.append(
                        CommonsenseFact(
                            subject=f.subject,
                            relation=f.relation,
                            target=f.target,
                            weight=f.weight,
                        )
                    )

        # Build structured prompt
        from core.prompt_builder import build_prompt

        prompt = build_prompt(
            question=question,
            objects=scene_objects,
            relations=scene_relations,
            commonsense=commonsense_facts,
            depth_avg=depth_avg,
        )

        # Stage 3 — Reasoning
        answer_text = await self._qwen.generate(
            system_prompt=prompt.system,
            user_prompt=prompt.user,
        )

        confidence = 0.85 if answer_text else None
        return (answer_text or "I could not generate an answer.", confidence)

    async def _fallback_answer(
        self, image: Image.Image, question: str
    ) -> tuple[str, float | None]:
        """Dự phòng khi Qwen chưa được tải: sử dụng chỉ phát hiện YOLO."""
        objects, img_w, img_h = await self._yolo.detect(image)
        if not objects:
            return "Tôi không nhận diện được đối tượng nào trong hình ảnh này.", 0.5

        from collections import Counter

        counts: Counter[str] = Counter(o.label for o in objects)
        items = ", ".join(
            f"{c} {n}{'s' if c > 1 else ''}"
            for n, c in sorted(counts.items(), key=lambda x: -x[1])
        )
        return f"Tôi đã phát hiện {sum(counts.values())} đối tượng: {items}.", 0.85



_service: VQAService | None = None


def get_service() -> VQAService:
    """Return the application-wide VQA service instance."""
    global _service
    if _service is None:
        _service = SpatialVQAService()
    return _service


async def init_service() -> None:
    """Called once at startup."""
    svc = get_service()
    await svc.initialize()


async def close_service() -> None:
    """Called once at shutdown."""
    svc = get_service()
    await svc.shutdown()
