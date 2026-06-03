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


_SYSTEM_TEMPLATE = """Bạn là một trợ lý trả lời câu hỏi về hình ảnh. Bạn trả lời câu hỏi về hình ảnh dựa trên thông tin scènes có cấu trúc.

Tuân theo các quy tắc sau:
1. Trả lời ngắn gọn dựa chỉ trên thông tin scènes được cung cấp.
2. Nếu thông tin không đủ, hãy nói điều bạn biết và điều chưa chắc chắn.
3. Sử dụng kiến thức thông thường để làm giàu câu trả lời khi có liên quan.
4. Cụ thể về quan hệ không gian (trái/phải/trên/dưới/bên trong/chứa).
5. Nêu mức độ tin cậy khi thích hợp."""


_USER_TEMPLATE = """## Detected Objects
{objects}

## Spatial Relationships
{spatial}

## Depth Information
{depth}

## Commonsense Knowledge
{commonsense}

## Question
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
        objects=obj_lines or "(không phát hiện đối tượng nào)",
        spatial=rel_lines or "(không có quan hệ không gian)",
        depth=depth_line,
        commonsense=cs_lines or "(không có kiến thức bổ sung)",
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
    # Map English spatial predicates to Vietnamese
    predicate_map = {
        "left_of": "bên trái",
        "right_of": "bên phải",
        "above": "trên",
        "below": "dưới",
        "contains": "chứa",
        "inside": "bên trong",
    }
    lines = []
    for rel in relations:
        vi_predicate = predicate_map.get(rel.predicate, rel.predicate)
        lines.append(
            f"  - {rel.subject} là {vi_predicate} {rel.object} "
            f"(độ tin cậy={rel.confidence:.2f})"
        )
    return "\n".join(lines)


def _format_depth(depth_avg: float | None) -> str:
    if depth_avg is None:
        return "  (không có sẵn)"
    if depth_avg < 0.3:
        desc = "gần camera"
    elif depth_avg < 0.6:
        desc = "ở khoảng cách trung bình"
    else:
        desc = "xa camera"
    return f"  Độ sâu trung bình của cảnh: {depth_avg:.3f} ({desc})"


def _format_commonsense(facts: Sequence[CommonsenseFact]) -> str:
    lines = []
    for fact in facts:
        lines.append(f"  - {fact.subject} {fact.relation} {fact.target} (weight={fact.weight:.1f})")
    return "\n".join(lines)
