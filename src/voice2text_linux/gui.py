from __future__ import annotations

import sys
import threading

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QStyle,
    QSystemTrayIcon,
)

from .app import Voice2TextApp
from .config import Config, save_config


WHISPER_MODELS = ["tiny", "base", "small", "medium", "large-v3-turbo", "large-v3"]
QWEN_MODELS = ["Qwen/Qwen3-ASR-0.6B", "Qwen/Qwen3-ASR-1.7B"]


class StatusBus(QObject):
    changed = Signal(str)


class SettingsDialog(QDialog):
    def __init__(self, config: Config, parent=None) -> None:
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Voice2Text 설정")
        self.setMinimumWidth(420)
        layout = QFormLayout(self)

        self.engine = QComboBox()
        self.engine.addItem("Whisper (가볍고 안정적)", "whisper")
        self.engine.addItem("Qwen3-ASR (한국어 정확도 우선)", "qwen")
        self.engine.setCurrentIndex(1 if config.engine == "qwen" else 0)
        layout.addRow("음성 인식 엔진", self.engine)

        self.whisper_model = QComboBox()
        self.whisper_model.addItems(WHISPER_MODELS)
        self.whisper_model.setCurrentText(config.model)
        layout.addRow("Whisper 모델", self.whisper_model)

        self.qwen_model = QComboBox()
        self.qwen_model.addItems(QWEN_MODELS)
        self.qwen_model.setCurrentText(config.qwen_model)
        layout.addRow("Qwen 모델", self.qwen_model)

        self.hotkey = QLineEdit(config.hotkey)
        self.hotkey.setPlaceholderText("예: f8")
        layout.addRow("Push-to-talk 키", self.hotkey)

        self.device = QComboBox()
        self.device.addItem("자동", "auto")
        self.device.addItem("CPU", "cpu")
        self.device.addItem("NVIDIA CUDA", "cuda")
        self.device.setCurrentIndex(max(0, self.device.findData(config.device)))
        layout.addRow("연산 장치", self.device)

        self.enter = QCheckBox("붙여넣은 뒤 Enter 누르기")
        self.enter.setChecked(config.press_enter_after_paste)
        layout.addRow("", self.enter)

        self.note = QLabel("변경 사항은 저장 후 앱을 다시 시작하면 적용됩니다.")
        self.note.setWordWrap(True)
        layout.addRow(self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def accept(self) -> None:
        hotkey = self.hotkey.text().strip().lower()
        if not hotkey:
            QMessageBox.warning(self, "단축키 필요", "Push-to-talk 키를 입력하세요.")
            return
        self.config.engine = self.engine.currentData()
        self.config.model = self.whisper_model.currentText()
        self.config.qwen_model = self.qwen_model.currentText()
        self.config.hotkey = hotkey
        self.config.device = self.device.currentData()
        self.config.press_enter_after_paste = self.enter.isChecked()
        save_config(self.config)
        super().accept()


class TrayController:
    def __init__(self, app: QApplication, config: Config) -> None:
        self.app = app
        self.config = config
        self.bus = StatusBus()
        self.bus.changed.connect(self.set_status)
        self.tray = QSystemTrayIcon(QIcon.fromTheme("audio-input-microphone"), app)
        if self.tray.icon().isNull():
            self.tray.setIcon(app.style().standardIcon(QStyle.SP_MediaVolume))
        menu = QMenu()
        settings = QAction("설정…", menu)
        settings.triggered.connect(self.show_settings)
        menu.addAction(settings)
        menu.addSeparator()
        quit_action = QAction("Voice2Text 종료", menu)
        quit_action.triggered.connect(app.quit)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("Voice2Text — 시작 중")
        self.tray.show()
        self.worker = threading.Thread(target=self._run_daemon, daemon=True)
        self.worker.start()

    def _run_daemon(self) -> None:
        Voice2TextApp(self.config, status=self.bus.changed.emit).run()

    def set_status(self, message: str) -> None:
        self.tray.setToolTip(f"Voice2Text — {message}")
        if message.startswith("✓") or "실패" in message:
            self.tray.showMessage("Voice2Text", message, QSystemTrayIcon.Information, 3500)

    def show_settings(self) -> None:
        dialog = SettingsDialog(self.config, self.tray.contextMenu())
        if dialog.exec():
            self.tray.showMessage(
                "Voice2Text",
                "설정을 저장했습니다. 적용하려면 Voice2Text를 종료 후 다시 실행하세요.",
                QSystemTrayIcon.Information,
                5000,
            )


def run_gui(config: Config) -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    controller = TrayController(app, config)
    # Keep the controller alive for the Qt event loop.
    app._voice2text_controller = controller
    sys.exit(app.exec())
