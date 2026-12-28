"""Privileged, directly rendered confirmation; never uses the live user's display."""
import fcntl
import json
import struct
import os
import sys

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton


def main():
    if os.geteuid() != 0 or os.environ.get("QT_QPA_PLATFORM") != "eglfs":
        return 1
    data = json.loads(sys.argv[1])
    app = QApplication([sys.argv[0]])
    app.setApplicationName("TuxOS")
    if app.platformName() != "eglfs":
        return 1
    window = QWidget()
    window.setWindowTitle("TuxOS")
    window.setStyleSheet("""
        QWidget { background: #191922; color: #f5f5f5; font-size: 18px; }
        QPushButton { background: #343544; border: 2px solid #71717c;
                     border-radius: 8px; padding: 16px; }
        QPushButton:focus { border-color: #fff; }
        QPushButton#erase { background: #9b242d; border-color: #e38689; }
        QPushButton#erase:disabled { background: #343544; }
    """)
    layout = QVBoxLayout(window)
    layout.setContentsMargins(24, 24, 24, 24)
    layout.setSpacing(18)

    def label(value, size):
        item = QLabel(value)
        item.setTextFormat(Qt.TextFormat.PlainText)
        item.setWordWrap(True)
        item.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = item.font()
        font.setPixelSize(size)
        item.setFont(font)
        return item

    layout.addWidget(label("TuxOS", 36))
    layout.addStretch(1)
    layout.addWidget(label(data["target"], 24))
    warning = label(data["warning"], 24)
    warning.setStyleSheet("color: #ffb9b9; font-weight: bold")
    layout.addWidget(warning)
    if "wifi" in data:
        layout.addWidget(label(data["wifi"], 18))
    layout.addStretch(1)
    buttons = QHBoxLayout()
    cancel = QPushButton(data["cancel"])
    erase = QPushButton(data["erase"])
    erase.setObjectName("erase")
    erase.setEnabled(False)
    cancel.clicked.connect(lambda: app.exit(1))
    def approve():
        # Even if an input event arrives after a VT switch, never approve
        # while the trusted screen is not actually the foreground console.
        active = struct.unpack("HHH", fcntl.ioctl(0, 0x5603, bytes(6)))[0]
        app.exit(42 if active == 9 else 1)

    erase.clicked.connect(approve)
    buttons.addWidget(cancel)
    buttons.addWidget(erase)
    layout.addLayout(buttons)
    window.showFullScreen()
    cancel.setFocus()

    def ready():
        erase.setEnabled(True)
        # Never infer consent from input that opened the unprivileged wizard.
        print("confirm", flush=True)

    QTimer.singleShot(900, ready)
    QTimer.singleShot(120000, lambda: app.exit(1))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
