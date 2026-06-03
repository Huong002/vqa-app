from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Sequence

import httpx

from core.config import settings

logger = logging.getLogger("vqa.conceptnet")


@dataclass(frozen=True)
class CommonsenseRelation:
    subject: str
    relation: str
    target: str
    weight: float


class ConceptNetClient:
    """Async client for the ConceptNet 5 REST API.

    No API key is required.  Responses are cached in-memory per session to
    avoid redundant network calls.
    """

    def __init__(self, api_url: str | None = None) -> None:
        self._api_url = (api_url or settings.conceptnet_api_url).rstrip("/")
        self._client: httpx.AsyncClient | None = None
        self._cache: dict[str, list[CommonsenseRelation]] = {}

    async def initialize(self) -> None:
        logger.info("--- Đang kết nối ConceptNet API ---")
        logger.info("ConceptNet: Đang tạo HTTP client...")
        self._client = httpx.AsyncClient(timeout=30.0)
        logger.info("--- ConceptNet API ĐÃ SẴN SÀNG ---")

    async def shutdown(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
        self._cache.clear()

    async def query(self, concept: str, limit: int = 10) -> list[CommonsenseRelation]:
        """Retrieve commonsense relations for *concept* from ConceptNet."""
        normalized = concept.strip().lower().replace(" ", "_")
        if not normalized:
            return []

        cached = self._cache.get(normalized)
        if cached is not None:
            return cached[:limit]

        url = f"{self._api_url}/c/en/{normalized}"
        params = {"limit": limit}

        if self._client is None:
            return []

        try:
            resp = await self._client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        results = _parse_conceptnet_response(normalized, data)
        self._cache[normalized] = results
        return results[:limit]


# ── Responses from ConceptNet are in the format:                         ──
#   {"edges": [{"start": {"label": "..."}, "end": {"label": "..."},
#               "rel": {"label": "/r/..."}, "weight": 1.0}, ...]}


def _parse_conceptnet_response(
    concept: str, data: dict
) -> list[CommonsenseRelation]:
    edges = data.get("edges", [])
    results: list[CommonsenseRelation] = []

    for edge in edges:
        rel_label = _rel_name(edge.get("rel", {}).get("label", ""))
        if not rel_label:
            continue

        start_label = _label(edge.get("start", {}))
        end_label = _label(edge.get("end", {}))
        weight = edge.get("weight", 0.5)

        # Normalise direction so *concept* is always the subject
        if start_label == concept:
            results.append(
                CommonsenseRelation(
                    subject=concept,
                    relation=rel_label,
                    target=end_label,
                    weight=float(weight),
                )
            )
        elif end_label == concept:
            inv = _INVERSE_REL.get(rel_label, rel_label)
            results.append(
                CommonsenseRelation(
                    subject=concept,
                    relation=inv,
                    target=start_label,
                    weight=float(weight),
                )
            )

    results.sort(key=lambda r: -r.weight)
    return results


_INVERSE_REL = {
    "IsA": "HasA",
    "PartOf": "HasPart",
    "UsedFor": "IsUsedFor",
    "LocatedNear": "LocatedNear",
}


def _rel_name(label: str) -> str:
    return label.rstrip("/").split("/")[-1]


def _label(node: dict) -> str:
    label = node.get("label", "")
    if isinstance(label, str):
        return label.strip().lower().replace(" ", "_")
    return ""
