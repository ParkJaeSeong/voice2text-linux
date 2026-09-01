# Voice2Text for Linux

macOS 버전의 동작을 Linux로 옮긴 개인용 로컬 받아쓰기 앱입니다. 지정한 전역 키를 누르는 동안 녹음하고, 놓으면 로컬 Whisper 또는 Qwen3-ASR 모델이 한국어 음성을 텍스트로 바꾼 뒤 현재 커서 위치에 붙여넣습니다. 음성은 외부 API로 전송하지 않습니다.

현재는 **X11을 정식 지원**합니다. 전역 단축키는 X11 키 grab으로 처리하므로 `F8`이 대상 앱에 전달되지 않습니다. GNOME Wayland는 보안 설계상 일반 앱이 전역 키 입력과 다른 앱의 커서 입력을 제어할 수 없어 아직 지원하지 않습니다.

## AppImage로 실행

GitHub Releases에서 `Voice2Text-x86_64.AppImage`를 내려받아 실행 권한을 준 뒤 시작합니다. AppImage에는 프로그램과 필요한 최소 Qt 런타임만 들어 있으며, Whisper와 Qwen 음성 모델은 포함하지 않습니다. 선택한 모델은 처음 사용할 때 사용자 캐시에 다운로드됩니다.

```bash
chmod +x Voice2Text-x86_64.AppImage
./Voice2Text-x86_64.AppImage
```

Ubuntu 24.04에서 AppImage가 FUSE 오류로 실행되지 않으면 호환 런타임을 설치하세요.

```bash
sudo apt install libfuse2t64
```

FUSE를 설치할 수 없는 환경에서는 `./Voice2Text-x86_64.AppImage --appimage-extract-and-run`으로 실행할 수 있습니다. AppImage는 X11 세션과 시스템의 PipeWire/ALSA 오디오 스택을 사용합니다.

## 사용 방식

- `F8` 누르기: 녹음 시작
- `F8`을 누르는 동안: 계속 녹음
- `F8` 떼기: 변환 후 현재 커서에 붙여넣기

`Fn`은 대다수 Linux 노트북에서 펌웨어가 처리해 OS에 일반 키 이벤트로 전달하지 않습니다. 따라서 기본 단축키를 `F8`로 두었고, 다른 키로 변경할 수 있습니다.

## 설치 (Ubuntu / Debian, X11)

```bash
sudo apt install portaudio19-dev python3-venv xclip libxcb-cursor0
/usr/bin/python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[gui]'
voice2text --init-config
voice2text
```

실행하면 시스템 트레이에 마이크 아이콘이 표시됩니다. 아이콘을 오른쪽 클릭해 **설정**을 열면 엔진·모델·단축키·연산 장치·Enter 동작을 변경할 수 있습니다. 저장한 설정은 앱을 다시 실행하면 적용됩니다.

처음 말한 뒤 `large-v3-turbo` 모델이 다운로드됩니다. 약 1.5GB의 디스크 공간이 필요하며, 이후 변환은 오프라인으로 동작합니다.

### Qwen3-ASR 사용

Qwen3-ASR은 별도 설치입니다. PyTorch와 모델이 추가로 필요하므로 NVIDIA GPU가 있으면 권장합니다.

```bash
pip install -e '.[gui,qwen]'
```

설정에서 **Qwen3-ASR**과 `0.6B` 또는 `1.7B` 모델을 선택하세요. 첫 사용 시 선택한 모델이 자동 다운로드됩니다. `0.6B`는 속도와 품질의 균형, `1.7B`는 메모리를 더 쓰는 대신 정확도가 높습니다.

## 설정

설정 파일: `~/.config/voice2text/config.json`

```json
{
  "hotkey": "f8",
  "engine": "whisper",
  "model": "large-v3-turbo",
  "qwen_model": "Qwen/Qwen3-ASR-0.6B",
  "language": "ko",
  "device": "auto",
  "compute_type": "int8",
  "press_enter_after_paste": false,
  "input_device": null
}
```

마이크 목록은 `voice2text --list-devices`로 확인할 수 있습니다. 필요한 경우 출력의 장치 이름 또는 번호를 `input_device`에 지정합니다. 단축키만 일시 변경하려면 `voice2text --hotkey f9`를 사용합니다.

`press_enter_after_paste`를 `true`로 하면 붙여넣은 뒤 Enter를 입력합니다. 채팅 전송과 터미널 명령 실행에 영향을 줄 수 있으므로 기본값은 `false`입니다.

## 실행 모드

기본 실행은 GUI 트레이 앱입니다. 화면 없이 터미널 로그만 보고 싶으면 다음을 사용하세요.

```bash
voice2text --daemon
```

## 개발 검증

```bash
pip install -e '.[dev]'
pytest
```

## macOS 버전과의 차이

Apple Speech는 Linux에서 사용할 수 없습니다. Whisper와 Qwen3-ASR은 모두 로컬에서 동작하며, 녹음 음성을 외부 API로 보내지 않습니다.

## 라이선스

[MIT](LICENSE)
