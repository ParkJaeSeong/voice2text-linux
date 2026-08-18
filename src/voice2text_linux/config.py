from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import json
from pathlib import Path


CONFIG_PATH = Path.home() / ".config" / "voice2text" / "config.json"


@dataclass
class Config:
    # Fn is not exposed as a key event on most Linux keyboards.  F8 is a reliable default.
    hotkey: str = "f8"
    model: str = "large-v3-turbo"
    engine: str = "whisper"
    qwen_model: str = "Qwen/Qwen3-ASR-0.6B"
    language: str = "ko"
    device: str = "auto"
    compute_type: str = "int8"
    press_enter_after_paste: bool = False
    input_device: str | None = None


def load_config(path: Path = CONFIG_PATH) -> Config:
    if not path.exists():
        return Config()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"설정 파일을 읽을 수 없습니다: {path}") from error
    allowed = {field.name for field in fields(Config)}
    return Config(**{key: value for key, value in payload.items() if key in allowed})


def save_config(config: Config, path: Path = CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(config), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
