from __future__ import annotations

import os
import shutil
import subprocess
import time


class PasteError(RuntimeError):
    pass


def _copy_to_clipboard(text: str) -> None:
    if shutil.which("wl-copy"):
        subprocess.run(["wl-copy", text], check=True)
        return
    if shutil.which("xclip"):
        subprocess.run(["xclip", "-selection", "clipboard"], input=text, text=True, check=True)
        return
    if shutil.which("xsel"):
        subprocess.run(["xsel", "--clipboard", "--input"], input=text, text=True, check=True)
        return
    raise PasteError("클립보드 도구가 없습니다. X11: xclip 또는 xsel, Wayland: wl-clipboard를 설치하세요.")


def paste_text(text: str, press_enter: bool = False) -> None:
    """Put text in the clipboard and send Ctrl+V to the focused application."""
    _copy_to_clipboard(text)
    session = os.environ.get("XDG_SESSION_TYPE", "").lower()
    if session == "wayland":
        if not shutil.which("ydotool"):
            raise PasteError("Wayland 자동 입력에는 ydotool이 필요합니다. README의 설정을 확인하세요.")
        # Linux input key codes: CTRL=29, V=47, ENTER=28.
        command = ["ydotool", "key", "29:1", "47:1", "47:0", "29:0"]
        subprocess.run(command, check=True)
        if press_enter:
            time.sleep(0.25)
            subprocess.run(["ydotool", "key", "28:1", "28:0"], check=True)
        return

    from pynput.keyboard import Controller, Key

    keyboard = Controller()
    with keyboard.pressed(Key.ctrl):
        keyboard.press("v")
        keyboard.release("v")
    if press_enter:
        time.sleep(0.25)
        keyboard.press(Key.enter)
        keyboard.release(Key.enter)
