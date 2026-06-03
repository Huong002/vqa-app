"""FastAPI router for VQA endpoints."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image

from core.config import settings
from core.schemas import AnswerResponse, AskRequest, AskResponse, ImageAnalyzeResponse
from core.vqa_service import VQAService, get_service

router = APIRouter(prefix="/images", tags=["vqa"])

# ── In-memory store ─────────────────────────────────────────────────────────
# Maps image_id -> dict with file path, metadata, chat history.
_store: dict[str, dict] = {}


def _load_pil(image_id: str) -> Image.Image:
    """Load the stored image as a PIL Image."""
    entry = _store.get(image_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found.")
    return Image.open(entry["path"])


def _ensure_upload_dir() -> Path:
    p = Path(settings.upload_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}


@router.post("/analyze", response_model=ImageAnalyzeResponse)
async def analyze_image(
    file: UploadFile = File(...),
    questions: list[str] | None = None,
    service: VQAService = Depends(get_service),
):
    """Upload an image and optionally answer a list of questions in one call.

    The image is stored server-side so further questions can be asked
    without re-uploading.
    """
    # ── Validate ────────────────────────────────────────────────────────
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{file.content_type}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_MIME))}.",
        )

    # ── Save ────────────────────────────────────────────────────────────
    upload_dir = _ensure_upload_dir()
    image_id = uuid.uuid4().hex
    ext = Path(file.filename or "image.jpg").suffix if file.filename else ".jpg"
    dest = upload_dir / f"{image_id}{ext}"

    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {settings.max_upload_mb} MB limit.",
        )
    dest.write_bytes(content)

    # ── Metadata ────────────────────────────────────────────────────────
    pil = Image.open(dest)
    width, height = pil.size

    _store[image_id] = {
        "path": dest,
        "filename": file.filename or "unknown",
        "width": width,
        "height": height,
        "chat": [],
    }

    # ── Answer optional initial questions ────────────────────────────────
    answers: list[AnswerResponse] = []
    if questions:
        # Run perception ONCE (YOLO + Depth + Spatial) — was repeated per question
        objects, spatial_rels, depth_avg = await service.perceive(pil)

        # Answer all questions in parallel sharing the same perception data
        tasks = [
            service.answer(pil, q, objects, spatial_rels, depth_avg)
            for q in questions
        ]
        results = await asyncio.gather(*tasks)

        for q, (text, conf) in zip(questions, results):
            answers.append(AnswerResponse(question=q, answer=text, confidence=conf))
            _store[image_id]["chat"].append({
                "question": q,
                "answer": text,
                "confidence": conf,
            })

    return ImageAnalyzeResponse(
        image_id=image_id,
        filename=file.filename or "unknown",
        width=width,
        height=height,
        answers=answers,
    )


@router.post("/{image_id}/ask", response_model=AskResponse)
async def ask_question(
    image_id: str,
    body: AskRequest,
    service: VQAService = Depends(get_service),
):
    """Ask a new question about a previously uploaded image."""
    pil = _load_pil(image_id)
    text, conf = await service.answer(pil, body.question)

    # Append to chat history
    _store[image_id]["chat"].append({
        "question": body.question,
        "answer": text,
        "confidence": conf,
    })

    return AskResponse(question=body.question, answer=text, confidence=conf)


@router.get("/{image_id}/chat")
async def get_chat_history(image_id: str):
    """Return the full question-answer history for an image."""
    entry = _store.get(image_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found.")
    return {"image_id": image_id, "chat": entry["chat"]}
