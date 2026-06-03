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


# Từ điển dịch 80 nhãn đối tượng COCO từ tiếng Anh sang tiếng Việt
COCO_TRANSLATION = {
    "person": "người", "bicycle": "xe đạp", "car": "ô tô", "motorcycle": "xe máy",
    "airplane": "máy bay", "bus": "xe buýt", "train": "tàu hỏa", "truck": "xe tải",
    "boat": "thuyền", "traffic light": "đèn giao thông", "fire hydrant": "vòi chữa cháy",
    "stop sign": "biển báo dừng", "parking meter": "đồng hồ đo giờ đỗ xe", "bench": "ghế băng",
    "bird": "con chim", "cat": "con mèo", "dog": "con chó", "horse": "con ngựa",
    "sheep": "con cừu", "cow": "con bò", "elephant": "con voi", "bear": "con gấu",
    "zebra": "ngựa vằn", "giraffe": "hươu cao cổ", "backpack": "ba lô", "umbrella": "cái ô",
    "handbag": "túi xách", "tie": "cà vạt", "suitcase": "vali", "frisbee": "đĩa bay đồ chơi",
    "skis": "ván trượt tuyết", "snowboard": "tấm trượt tuyết", "sports ball": "quả bóng thể thao",
    "kite": "con diều", "baseball bat": "gậy bóng chày", "baseball glove": "găng tay bóng chày",
    "skateboard": "ván trượt", "surfboard": "ván lướt sóng", "tennis racket": "vợt tennis",
    "bottle": "chai nước", "wine glass": "ly rượu", "cup": "cái cốc", "fork": "cái nĩa",
    "knife": "con dao", "spoon": "cái thìa", "bowl": "cái bát",
    "banana": "quả chuối", "apple": "quả táo", "sandwich": "bánh mì kẹp", "orange": "quả cam",
    "broccoli": "súp lơ xanh", "carrot": "củ cà rốt", "hot dog": "bánh mì xúc xích",
    "pizza": "bánh pizza", "donut": "bánh donut", "cake": "bánh ngọt", "chair": "cái ghế",
    "couch": "ghế sofa", "potted plant": "chậu cây", "bed": "cái giường", "dining table": "bàn ăn",
    "toilet": "bồn cầu", "tv": "tivi", "laptop": "máy tính xách tay", "mouse": "chuột máy tính",
    "remote": "điều khiển từ xa", "keyboard": "bàn phím", "cell phone": "điện thoại di động",
    "microwave": "lò vi sóng", "oven": "lò nướng", "toaster": "máy nướng bánh mì",
    "sink": "bồn rửa", "refrigerator": "tủ lạnh", "book": "quyển sách", "clock": "đồng hồ",
    "vase": "bình hoa", "scissors": "cái kéo", "teddy bear": "gấu bông", "hair drier": "máy sấy tóc",
    "toothbrush": "bàn chải đánh răng"
}

# Từ điển dịch các mối quan hệ ConceptNet phổ biến sang tiếng Việt
CONCEPTNET_RELATION_TRANSLATION = {
    "IsA": "là một loại của",
    "PartOf": "là một phần của",
    "HasA": "có",
    "UsedFor": "được dùng để",
    "CapableOf": "có khả năng",
    "AtLocation": "thường ở",
    "HasProperty": "có đặc tính là",
    "MadeOf": "được làm từ",
    "Causes": "gây ra",
    "Desires": "muốn",
    "CreatedBy": "được tạo bởi",
    "Synonym": "đồng nghĩa với",
    "DerivedFrom": "nguồn gốc từ",
    "HasContext": "có ngữ cảnh là",
    "RelatedTo": "liên quan đến",
    "Antonym": "trái nghĩa với",
    "SimilarTo": "tương tự như",
    "DistinctFrom": "khác biệt với",
    "HasSubevent": "có sự kiện con là",
    "HasFirstSubevent": "sự kiện đầu tiên là",
    "HasLastSubevent": "sự kiện cuối cùng là",
    "HasPrerequisite": "cần điều kiện tiên quyết là",
    "MotivatedByGoal": "được thúc đẩy bởi mục tiêu",
    "DesireOf": "là mong muốn của",
    "NotUsedFor": "không được dùng để",
    "NotCapableOf": "không có khả năng",
    "NotDesires": "không muốn",
    "SymbolOf": "là biểu tượng của",
    "DefinedAs": "được định nghĩa là",
    "MannerOf": "là cách thức của",
    "LocatedNear": "nằm gần"
}


_SYSTEM_TEMPLATE = """Bạn là một trợ lý ảo VQA (Visual Question Answering) thông minh. Bạn có nhiệm vụ trả lời câu hỏi bằng tiếng Việt dựa trên dữ liệu phân tích hình ảnh (scènes) được cung cấp.

Tuân thủ nghiêm ngặt các quy tắc sau:
1. Trả lời ngắn gọn, tự nhiên và trôi chảy bằng tiếng Việt.
2. Chỉ trả lời dựa trên các đối tượng và mối quan hệ thực tế được liệt kê trong ngữ cảnh. Không được tự bịa ra đối tượng hoặc câu chuyện không có trong dữ liệu cảnh.
3. Nếu dữ liệu cảnh không đủ thông tin để trả lời câu hỏi một cách chắc chắn, hãy trả lời trung thực là thông tin chưa đủ hoặc không thể xác định.
4. Cụ thể về quan hệ không gian (trái, phải, trên, dưới, trong, ngoài).
5. Nêu mức độ tin cậy khi thích hợp."""


_USER_TEMPLATE = """## Các đối tượng phát hiện được
{objects}

## Mối quan hệ không gian
{spatial}

## Thông tin độ sâu cảnh vật
{depth}

## Tri thức bổ sung bổ trợ
{commonsense}

## Câu hỏi cần trả lời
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
        # Dịch tên đối tượng sang tiếng Việt
        label_vi = COCO_TRANSLATION.get(obj.label.lower(), obj.label)
        lines.append(
            f"  [{i}] {label_vi} (độ tin cậy={obj.confidence:.2f}, "
            f"tọa độ=({x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f}), "
            f"độ sâu tương đối={obj.depth_avg:.3f})"
        )
    return "\n".join(lines)


def _format_relations(relations: Sequence[SceneRelation]) -> str:
    # Bản đồ dịch quan hệ không gian
    predicate_map = {
        "left_of": "bên trái",
        "right_of": "bên phải",
        "above": "phía trên",
        "below": "phía dưới",
        "contains": "chứa",
        "inside": "bên trong",
    }
    lines = []
    for rel in relations:
        vi_predicate = predicate_map.get(rel.predicate, rel.predicate)
        # Dịch tên đối tượng chủ thể và tân ngữ sang tiếng Việt
        subj_vi = COCO_TRANSLATION.get(rel.subject.lower(), rel.subject)
        obj_vi = COCO_TRANSLATION.get(rel.object.lower(), rel.object)
        lines.append(
            f"  - {subj_vi} nằm {vi_predicate} {obj_vi} "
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
        # Dịch chủ thể, quan hệ ngữ nghĩa và đích ngữ sang tiếng Việt
        subj_vi = COCO_TRANSLATION.get(fact.subject.lower(), fact.subject)
        rel_vi = CONCEPTNET_RELATION_TRANSLATION.get(fact.relation, fact.relation)
        target_vi = COCO_TRANSLATION.get(fact.target.lower(), fact.target.replace("_", " "))
        lines.append(f"  - {subj_vi} {rel_vi} {target_vi} (độ tin cậy={fact.weight:.1f})")
    return "\n".join(lines)
