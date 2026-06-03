from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class SceneObject:
    label: str
    confidence: float
    bbox: tuple[float, float, float, float]
    depth_avg: float


@dataclass(frozen=True)
class SceneRelation:
    subject: str
    predicate: str
    object: str
    confidence: float


@dataclass(frozen=True)
class CommonsenseFact:
    subject: str
    relation: str
    target: str
    weight: float


@dataclass(frozen=True)
class StructuredPrompt:
    """The structured prompt fed to the Qwen model."""

    system: str
    user: str


_SYSTEM_TEMPLATE = """Bạn là trợ lý trả lời câu hỏi trực quan (Visual Question Answering). Bạn trả lời câu hỏi về hình ảnh dựa trên thông tin khung cảnh đã được cấu trúc.

Tuân thủ các quy tắc sau:
1. Trả lời ngắn gọn, chỉ dựa trên thông tin khung cảnh được cung cấp.
2. Nếu thông tin không đủ, hãy nêu rõ những gì bạn biết và những gì chưa chắc chắn.
3. Sử dụng kiến thức thông thường để làm phong phú câu trả lời khi phù hợp.
4. Hãy cụ thể về mối quan hệ không gian (trái/phải/trên/dưới/bên trong/chứa).
5. Đề cập đến mức độ tin cậy khi thích hợp."""


_USER_TEMPLATE = """## Đối tượng phát hiện
{objects}

## Quan hệ không gian
{spatial}

## Thông tin chiều sâu
{depth}

## Kiến thức thông thường
{commonsense}

## Câu hỏi
{question}"""


def build_prompt(
    question: str,
    objects: Sequence[SceneObject],
    relations: Sequence[SceneRelation] = (),
    commonsense: Sequence[CommonsenseFact] = (),
    depth_avg: float | None = None,
) -> StructuredPrompt:
    """Assemble the structured prompt *S_prompt* from scene information."""
    obj_lines = _format_objects(objects)
    rel_lines = _format_relations(relations)
    cs_lines = _format_commonsense(commonsense)
    depth_line = _format_depth(depth_avg)

    user = _USER_TEMPLATE.format(
        question=question,
        objects=obj_lines or "(none detected)",
        spatial=rel_lines or "(no spatial relationships)",
        depth=depth_line,
        commonsense=cs_lines or "(no additional knowledge)",
    )

    return StructuredPrompt(system=_SYSTEM_TEMPLATE, user=user)


def _format_objects(objects: Sequence[SceneObject]) -> str:
    lines = []
    for i, obj in enumerate(objects, 1):
        x1, y1, x2, y2 = obj.bbox
        lines.append(
            f"  [{i}] {obj.label} (confidence={obj.confidence:.2f}, "
            f"bbox=({x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f}), "
            f"depth={obj.depth_avg:.3f})"
        )
    return "\n".join(lines)


def _format_relations(relations: Sequence[SceneRelation]) -> str:
    lines = []
    for rel in relations:
        lines.append(
            f"  - {rel.subject} is {rel.predicate} {rel.object} "
            f"(confidence={rel.confidence:.2f})"
        )
    return "\n".join(lines)


def _format_depth(depth_avg: float | None) -> str:
    if depth_avg is None:
        return "  (not available)"
    if depth_avg < 0.3:
        desc = "close to the camera"
    elif depth_avg < 0.6:
        desc = "at medium distance"
    else:
        desc = "far from the camera"
    return f"  Average scene depth: {depth_avg:.3f} ({desc})"


def _format_commonsense(facts: Sequence[CommonsenseFact]) -> str:
    lines = []
    for fact in facts:
        lines.append(f"  - {fact.subject} {fact.relation} {fact.target} (weight={fact.weight:.1f})")
    return "\n".join(lines)
