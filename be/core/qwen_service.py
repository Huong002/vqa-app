from __future__ import annotations

from pathlib import Path

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TextStreamer,
)

from core.config import settings


class QwenService:
    """Qwen2.5-1.5B causal LM for answer generation.

    Supports two loading modes:
    - **Full model**: the local ``model_path`` contains ``config.json``
      with ``model_type`` (e.g. after a previous HF download).
    - **LoRA adapter**: the local ``model_path`` contains ``adapter_config.json``
      and PEFT weight files. The base model is downloaded from HuggingFace
      and the adapter is applied on top.
    """

    def __init__(self, model_path: str | Path | None = None) -> None:
        self._model_dir = Path(model_path or settings.qwen_model_path)
        self._model_name = settings.qwen_model_name
        self._model: AutoModelForCausalLM | None = None
        self._tokenizer: AutoTokenizer | None = None

    async def initialize(self) -> None:
        config_path = self._model_dir / "config.json"
        adapter_config_path = self._model_dir / "adapter_config.json"

        has_full_model = config_path.exists()
        has_adapter = adapter_config_path.exists()

        tokenizer_path = (
            str(self._model_dir) if self._model_dir.exists() else self._model_name
        )
        self._tokenizer = AutoTokenizer.from_pretrained(
            tokenizer_path,
            trust_remote_code=False,
            padding_side="left",
        )
        if self._tokenizer.pad_token is None:
            self._tokenizer.pad_token = self._tokenizer.eos_token

        if has_full_model:
            self._model = AutoModelForCausalLM.from_pretrained(
                str(self._model_dir),
                torch_dtype=torch.float32,
                trust_remote_code=False,
            )
        else:
            self._model = AutoModelForCausalLM.from_pretrained(
                self._model_name,
                torch_dtype=torch.float32,
                trust_remote_code=False,
            )

            if has_adapter:
                from peft import PeftModel

                self._model = PeftModel.from_pretrained(
                    self._model, str(self._model_dir)
                )

        self._model.to("cpu")
        self._model.eval()

        if not has_adapter and self._model_dir.is_dir():
            self._tokenizer.save_pretrained(str(self._model_dir))
            if not has_full_model:
                self._model.config.save_pretrained(str(self._model_dir))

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
