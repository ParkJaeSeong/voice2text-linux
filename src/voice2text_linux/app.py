from __future__ import annotations

import argparse
import sys
import threading
import time
from collections.abc import Callable

import numpy as np
from .config import Config, load_config, save_config
from .paste import PasteError, paste_text


class Voice2TextApp:
    def __init__(self, config: Config, status: Callable[[str], None] | None = None) -> None:
        # Keep native audio/model imports out of configuration-only commands.
        from .audio import Recorder
        from .transcriber import QwenTranscriber, Transcriber

        self.config = config
        self.recorder = Recorder(config.input_device)
        self.transcriber = (
            QwenTranscriber(config.qwen_model, config.device)
            if config.engine == "qwen"
            else Transcriber(config.model, config.device, config.compute_type)
        )
        self.status = status or (lambda message: print(message, flush=True))
        self._busy = False
        self._lock = threading.Lock()

    def on_press(self) -> None:
        if not self._busy and not self.recorder.recording:
            try:
                self.recorder.start()
                self.status("🔴 녹음 중")
            except Exception as error:
                self.status(f"녹음 시작 실패: {error}")

    def on_release(self) -> None:
        if self.recorder.recording:
            audio = self.recorder.stop()
            duration = audio.size / self.recorder.sample_rate
            peak = float(np.abs(audio).max()) if audio.size else 0.0
            if audio.size < self.recorder.sample_rate // 4:
                self.status("녹음이 너무 짧아 취소했습니다.")
                return
            self.status(f"녹음 완료 — {duration:.1f}초, 입력 레벨 {peak:.3f}")
            if peak < 0.005:
                self.status("입력 레벨이 너무 낮습니다. 마이크·입력 볼륨을 확인하세요.")
                return
            self._busy = True
            threading.Thread(target=self._transcribe_and_paste, args=(audio,), daemon=True).start()

    def _transcribe_and_paste(self, audio) -> None:
        try:
            self.status("⏳ 변환 중")
            text = self.transcriber.transcribe(audio, self.config.language)
            if not text:
                self.status("인식된 텍스트가 없습니다.")
                return
            paste_text(text, self.config.press_enter_after_paste)
            self.status(f"✓ {text}")
        except PasteError as error:
            self.status(f"붙여넣기 실패: {error}")
        except Exception as error:
            self.status(f"음성 변환 실패: {error}")
        finally:
            self._busy = False

    def run(self) -> None:
        from .x11_hotkey import X11Hotkey

        self.status(f"대기 중 — {self.config.hotkey.upper()}을 누르는 동안 말하세요")
        X11Hotkey(self.config.hotkey, self.on_press, self.on_release).run()


def main() -> None:
    parser = argparse.ArgumentParser(description="Local push-to-talk dictation for Linux")
    parser.add_argument("--hotkey", help="push-to-talk key, e.g. f8 or f9")
    parser.add_argument("--list-devices", action="store_true", help="list microphone devices and exit")
    parser.add_argument("--init-config", action="store_true", help="write the default config and exit")
    parser.add_argument("--daemon", action="store_true", help="run without the graphical tray")
    parser.add_argument("--diagnose", action="store_true", help="record five seconds and print audio/model diagnostics")
    args = parser.parse_args()
    if args.list_devices:
        import sounddevice as sd

        print(sd.query_devices())
        return
    config = load_config()
    if args.hotkey:
        config.hotkey = args.hotkey.lower()
    if args.init_config:
        save_config(config)
        print("설정 파일을 만들었습니다: ~/.config/voice2text/config.json")
        return
    if args.diagnose:
        diagnose(config)
        return
    if args.daemon:
        Voice2TextApp(config).run()
        return
    try:
        from .gui import run_gui
    except ImportError as error:
        raise SystemExit("GUI에는 `pip install -e '.[gui]'` 설치가 필요합니다. 터미널 모드는 --daemon을 사용하세요.") from error
    run_gui(config)


def diagnose(config: Config) -> None:
    """Safely test recording and transcription without pasting into another app."""
    app = Voice2TextApp(config)
    print("진단 녹음을 시작합니다. 지금부터 5초간 말하세요.", flush=True)
    app.recorder.start()
    time.sleep(5)
    audio = app.recorder.stop()
    peak = float(np.abs(audio).max()) if audio.size else 0.0
    rms = float(np.sqrt(np.mean(audio**2))) if audio.size else 0.0
    print(f"녹음: {audio.size / app.recorder.sample_rate:.1f}초, peak={peak:.4f}, rms={rms:.4f}", flush=True)
    if peak < 0.005:
        raise SystemExit("입력 레벨이 너무 낮습니다. OS 마이크 설정과 입력 장치를 확인하세요.")
    print(f"{config.engine} 모델 변환 중…", flush=True)
    text = app.transcriber.transcribe(audio, config.language)
    print(f"결과: {text or '(인식된 텍스트 없음)'}", flush=True)


if __name__ == "__main__":
    main()
