from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from shapely import box
from shapely.geometry import Polygon


@dataclass(frozen=True)
class DetectedObject:
    label: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def polygon(self) -> Polygon:
        return box(self.x1, self.y1, self.x2, self.y2)

    @property
    def center(self) -> tuple[float, float]:
        cx = (self.x1 + self.x2) / 2.0
        cy = (self.y1 + self.y2) / 2.0
        return (cx, cy)

    @property
    def area(self) -> float:
        return self.polygon.area


@dataclass(frozen=True)
class SpatialRelation:
    subject: str
    predicate: str
    object: str
    confidence: float


def compute_spatial_relations(
    objects: Sequence[DetectedObject],
    img_width: float,
    img_height: float,
) -> list[SpatialRelation]:
    """Compute spatial predicates between every pair of detected objects.

    Returns one ``SpatialRelation`` per directed pair when a meaningful
    geometric relationship exists.
    """
    if len(objects) < 2:
        return []

    mid_x = img_width / 2.0
    mid_y = img_height / 2.0

    relations: list[SpatialRelation] = []

    for a in objects:
        for b in objects:
            if a is b:
                continue

            pred, conf = _predicate_between(a, b, mid_x, mid_y)
            if pred is not None:
                relations.append(
                    SpatialRelation(
                        subject=a.label,
                        predicate=pred,
                        object=b.label,
                        confidence=conf,
                    )
                )

    return relations


def _predicate_between(
    a: DetectedObject,
    b: DetectedObject,
    mid_x: float,
    mid_y: float,
) -> tuple[str | None, float]:
    """Determine the spatial predicate from object *a* to object *b*."""
    ax, ay = a.center
    bx, by = b.center

    overlap = a.polygon.intersection(b.polygon).area
    min_area = min(a.area, b.area)

    # Overlap / containment
    if min_area > 0 and overlap / min_area > 0.3:
        if a.area > b.area:
            return ("contains", 0.85)
        else:
            return ("inside", 0.85)

    # Directional predicates
    dx = bx - ax
    dy = by - ay

    # Normalise by image dimensions to get relative distance
    rel_dx = dx / (img_width if img_width else 1)
    rel_dy = dy / (img_height if img_height else 1)
    _img_width, _img_height = img_width, img_height  # for closure below

    def _classify_direction(
        dx: float, dy: float
    ) -> tuple[str | None, float]:
        abs_dx = abs(dx)
        abs_dy = abs(dy)

        # Strong horizontal
        if abs_dx > abs_dy * 1.5 and abs_dx > 0.05:
            if dx > 0:
                return ("left_of", 0.7 + min(abs_dx, 0.25))
            else:
                return ("right_of", 0.7 + min(abs_dx, 0.25))

        # Strong vertical
        if abs_dy > abs_dx * 1.5 and abs_dy > 0.05:
            if dy > 0:
                return ("above", 0.7 + min(abs_dy, 0.25))
            else:
                return ("below", 0.7 + min(abs_dy, 0.25))

        return (None, 0.0)

    result = _classify_direction(rel_dx, rel_dy)
    if result[0] is not None:
        return result

    # Weak directional — check image-relative position
    if abs(ax - mid_x) / (mid_x or 1) < 0.3 and abs(bx - mid_x) / (mid_x or 1) < 0.3:
        # Both near vertical centre — purely vertical
        if ay < by:
            return ("above", 0.5)
        return ("below", 0.5)

    if abs(ay - mid_y) / (mid_y or 1) < 0.3 and abs(by - mid_y) / (mid_y or 1) < 0.3:
        # Both near horizontal centre — purely horizontal
        if ax < bx:
            return ("left_of", 0.5)
        return ("right_of", 0.5)

    return (None, 0.0)
