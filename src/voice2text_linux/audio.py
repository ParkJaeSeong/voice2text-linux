from __future__ import annotations

import threading

import numpy as np
import sounddevice as sd


class Recorder:
    """A 16 kHz mono recorder kept deliberately independent of the UI."""

    sample_rate = 16_000

    def __init__(self, device: str | None = None) -> None:
        self.device = device
        self._chunks: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self._lock = threading.Lock()

    @property
    def recording(self) -> bool:
        return self._stream is not None

    def start(self) -> None:
        if self.recording:
            return
        self._chunks = []

        def callback(indata: np.ndarray, frames: int, time: object, status: sd.CallbackFlags) -> None:
            if status:
                # A dropped frame is preferable to stopping a dictation session.
                pass
            with self._lock:
                self._chunks.append(indata[:, 0].copy())

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            device=self.device,
            callback=callback,
        )
        self._stream.start()

    def stop(self) -> np.ndarray:
        stream, self._stream = self._stream, None
        if stream is None:
            return np.empty(0, dtype=np.float32)
        stream.stop()
        stream.close()
        with self._lock:
            return np.concatenate(self._chunks) if self._chunks else np.empty(0, dtype=np.float32)
