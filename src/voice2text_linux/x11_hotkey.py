"""A selective X11 key grab for push-to-talk.

Unlike a general keyboard listener with blanket event suppression, this only
consumes the configured key and leaves every other key available to the active
application.
"""

from __future__ import annotations

import threading


class X11Hotkey:
    # X11 auto-repeat is represented as a synthetic KeyRelease/KeyPress pair.
    # Waiting briefly before accepting a release lets the following repeated
    # press cancel it, while a real release still stops recording promptly.
    repeat_guard_seconds = 0.12

    def __init__(self, key_name: str, on_press, on_release) -> None:
        from Xlib import X, XK, display

        self.X = X
        self.display = display.Display()
        self.root = self.display.screen().root
        keysym = XK.string_to_keysym(key_name.upper())
        if keysym == 0:
            raise ValueError(f"X11에서 알 수 없는 단축키입니다: {key_name}")
        self.keycode = self.display.keysym_to_keycode(keysym)
        self.on_press = on_press
        self.on_release = on_release
        self._release_timer: threading.Timer | None = None
        self._release_generation = 0
        self._timer_lock = threading.Lock()
        # Capture with Caps Lock/Num Lock on as well.
        self.modifiers = (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask)

    def run(self) -> None:
        for modifiers in self.modifiers:
            self.root.grab_key(
                self.keycode,
                modifiers,
                False,
                self.X.GrabModeAsync,
                self.X.GrabModeAsync,
            )
        self.display.sync()
        try:
            while True:
                event = self.display.next_event()
                if event.type == self.X.KeyPress and event.detail == self.keycode:
                    self._cancel_deferred_release()
                    self.on_press()
                elif event.type == self.X.KeyRelease and event.detail == self.keycode:
                    self._defer_release()
        finally:
            self._cancel_deferred_release()
            for modifiers in self.modifiers:
                self.root.ungrab_key(self.keycode, modifiers)
            self.display.sync()

    def _defer_release(self) -> None:
        with self._timer_lock:
            self._release_generation += 1
            generation = self._release_generation
            if self._release_timer is not None:
                self._release_timer.cancel()
            self._release_timer = threading.Timer(
                self.repeat_guard_seconds, self._finish_release, args=(generation,)
            )
            self._release_timer.daemon = True
            self._release_timer.start()

    def _cancel_deferred_release(self) -> None:
        with self._timer_lock:
            self._release_generation += 1
            if self._release_timer is not None:
                self._release_timer.cancel()
                self._release_timer = None

    def _finish_release(self, generation: int) -> None:
        with self._timer_lock:
            if generation != self._release_generation:
                return
            self._release_timer = None
        self.on_release()
