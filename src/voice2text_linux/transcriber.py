from __future__ import annotations

import numpy as np


class Transcriber:
    def __init__(self, model_name: str, device: str, compute_type: str) -> None:
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    def transcribe(self, audio: np.ndarray, language: str) -> str:
        if audio.size == 0:
            return ""
        segments, _ = self._get_model().transcribe(
            audio,
            language=language,
            task="transcribe",
            beam_size=5,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()


class QwenTranscriber:
    """Qwen3-ASR's official Transformers backend (installed separately)."""

    def __init__(self, model_name: str, device: str) -> None:
        self.model_name = model_name
        self.device = device
        self._model = None

    def _get_model(self):
        if self._model is None:
            try:
                import torch
                from qwen_asr import Qwen3ASRModel
            except ImportError as error:
                raise RuntimeError(
                    "Qwen 엔진에는 `pip install -e '.[qwen]'` 설치가 필요합니다."
                ) from error
            device_map = "cuda:0" if self.device == "cuda" or (
                self.device == "auto" and torch.cuda.is_available()
            ) else "cpu"
            dtype = torch.float16 if device_map.startswith("cuda") else torch.float32
            self._model = Qwen3ASRModel.from_pretrained(
                self.model_name,
                dtype=dtype,
                device_map=device_map,
                max_new_tokens=256,
            )
        return self._model

    def transcribe(self, audio: np.ndarray, language: str) -> str:
        if audio.size == 0:
            return ""
        language_name = {"ko": "Korean", "en": "English"}.get(language)
        result = self._get_model().transcribe(audio=(audio, 16_000), language=language_name)
        return result[0].text.strip()
