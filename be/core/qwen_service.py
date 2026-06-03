from __future__ import annotations

import logging
from pathlib import Path

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TextStreamer,
)

from core.config import settings

logger = logging.getLogger("vqa.qwen")


class QwenService:
    """Qwen2.5-0.5B causal LM for answer generation.

    The model weights will be downloaded from HuggingFace on first
    ``initialize()`` if the local path does not contain safetensors.
    """

    def __init__(self, model_path: str | Path | None = None) -> None:
        self._model_dir = Path(model_path or settings.qwen_model_path)
        self._model_name = settings.qwen_model_name
        self._model: AutoModelForCausalLM | None = None
        self._tokenizer: AutoTokenizer | None = None

    async def initialize(self) -> None:
        logger.info("--- Đang bắt đầu tải mô hình Qwen2.5-0.5B ---")
        import os

        has_safetensors = any(
            self._model_dir.glob("*.safetensors")
        )

        if has_safetensors:
            local_path = str(self._model_dir)
            logger.info("Qwen: Tìm thấy local weights, load từ ổ cứng...")
        else:
            local_path = self._model_name
            logger.info(
                "Qwen: Không tìm thấy local weights, sẽ tải ~1GB từ Hugging Face..."
            )

        logger.info("Qwen: Đang tải tokenizer...")
        self._tokenizer = AutoTokenizer.from_pretrained(
            local_path,
            trust_remote_code=False,
            padding_side="left",
        )
        if self._tokenizer.pad_token is None:
            self._tokenizer.pad_token = self._tokenizer.eos_token
        logger.info("Qwen: Tokenizer đã sẵn sàng")

        logger.info("Qwen: Đang tải model weights (có thể mất vài phút)...")
        self._model = AutoModelForCausalLM.from_pretrained(
            local_path,
            torch_dtype=torch.float32,
            trust_remote_code=False,
        )
        logger.info("Qwen: Đưa model lên CPU và set eval mode...")
        self._model.to("cpu")
        self._model.eval()

        # Write downloaded files back to local dir when sourced from HF
        if not has_safetensors and self._model_dir.is_dir():
            logger.info("Qwen: Lưu cached weights xuống ổ cứng...")
            self._tokenizer.save_pretrained(str(self._model_dir))
            self._model.config.save_pretrained(str(self._model_dir))

        logger.info("--- Qwen2.5-0.5B ĐÃ SẴN SÀNG ---")

    async def shutdown(self) -> None:
        self._model = None
        self._tokenizer = None

    @property
    def ready(self) -> bool:
        return self._model is not None and self._tokenizer is not None

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_new_tokens: int = 256,
        temperature: float = 0.3,
    ) -> str:
        """Generate a single answer using the Qwen chat template."""
        if not self.ready:
            return "Model is not loaded yet."

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        text = self._tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )

        inputs = self._tokenizer(text, return_tensors="pt", truncation=True)

        with torch.no_grad():
            outputs = self._model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                do_sample=temperature > 0,
                pad_token_id=self._tokenizer.pad_token_id,
                eos_token_id=self._tokenizer.eos_token_id,
            )

        input_len = inputs["input_ids"].shape[1]
        answer_tokens = outputs[0][input_len:]
        answer = self._tokenizer.decode(answer_tokens, skip_special_tokens=True)
        return answer.strip()
