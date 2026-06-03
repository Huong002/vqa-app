from __future__ import annotations

import json
import logging
import re
from collections import Counter
from pathlib import Path

from core.config import settings

logger = logging.getLogger("vqa.scene_graph")

_STOP_WORDS = frozenset(
    "a an the is are was were what which who where when how many much do does did "
    "i you he she it we they this that these those in on at to for of with "
    "about as into through during before after above below between out off over under "
    "again further then once here there all each every both few more most other some "
    "such no nor not only own same so than too very just because but or and "
    "can will would could should may might shall has have had been being "
    "do be am being done get gets got getting having doing going going".split()
)


class SceneGraphStore:
    """In-memory store of Visual Genome scene-graph entries.

    Supports keyword-based question matching against both English and
    Vietnamese question fields.
    """

    def __init__(self, path: str | Path | None = None) -> None:
        self._path = Path(path or settings.scene_graph_path)
        self._entries: list[dict] = []

    async def initialize(self) -> None:
        logger.info("--- Đang tải Scene Graph data ---")
        logger.info("SceneGraph: Đang load file JSONL...")
        self._load()
        logger.info("SceneGraph: Đã load %d entries", self.count)
        logger.info("--- Scene Graph ĐÃ SẴN SÀNG ---")

    async def shutdown(self) -> None:
        self._entries.clear()

    def _load(self) -> None:
        if not self._path.exists():
            return
        with open(self._path, encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if stripped:
                    self._entries.append(json.loads(stripped))

    @property
    def count(self) -> int:
        return len(self._entries)

    def query(self, question: str, min_score: float = 0.4) -> list[dict]:
        """Return scene-graph entries whose question overlaps with *user_q*."""
        user_tokens = _tokenize(question)
        if not user_tokens:
            return []

        scored: list[tuple[float, dict]] = []
        for entry in self._entries:
            en_tokens = _tokenize(entry.get("question", ""))
            vi_tokens = _tokenize(entry.get("translated_question", ""))
            en_overlap = len(user_tokens & en_tokens) / len(user_tokens)
            vi_overlap = len(user_tokens & vi_tokens) / len(user_tokens)
            score = max(en_overlap, vi_overlap)
            if score >= min_score:
                scored.append((score, entry))

        scored.sort(key=lambda x: -x[0])
        return [entry for _, entry in scored]

    def get_objects(self, top_k: int = 50) -> list[str]:
        """Return the most frequent object labels across all entries."""
        counter: Counter[str] = Counter()
        for entry in self._entries:
            for obj in entry.get("objects", []):
                name = obj.get("name", "")
                if name:
                    counter[name] += 1
        return [name for name, _ in counter.most_common(top_k)]

    def get_relations(self, top_k: int = 50) -> list[tuple[str, str, str]]:
        """Return the most frequent (subject, predicate, object) triples."""
        counter: Counter[tuple[str, str, str]] = Counter()
        for entry in self._entries:
            for rel in entry.get("relationships", []):
                subj = rel.get("subject", "")
                pred = rel.get("predicate", "")
                obj = rel.get("object", "")
                if subj and pred and obj:
                    counter[(subj, pred, obj)] += 1
        return [triple for triple, _ in counter.most_common(top_k)]


def _tokenize(text: str) -> set[str]:
    return {
        w
        for w in re.findall(r"[a-z0-9]+", text.lower())
        if w not in _STOP_WORDS and len(w) > 1
    }
