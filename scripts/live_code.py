"""Read-only two-pane view of local Python sources."""

from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QPlainTextEdit,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

root = Path(__file__).resolve().parents[1]
app = QApplication([])
window = QSplitter()
window.setWindowTitle("K E R N S I G H T   /   Live source")
window.setStyleSheet(
    "QWidget{background:#151518;color:#F5F5F5} QComboBox{padding:10px;border-bottom:2px solid #DC2626} QPlainTextEdit{background:#0B0B0D;padding:6px}"
)


class Pane(QWidget):
    def __init__(self, preferred):
        super().__init__()
        layout = QVBoxLayout(self)
        self.choice = QComboBox()
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setFont(QFont("Consolas", 11))
        layout.addWidget(self.choice)
        layout.addWidget(self.view)
        self.preferred = preferred
        self.last = None
        self.refresh()

    def refresh(self):
        files = sorted(
            str(p.relative_to(root)).replace(chr(92), "/")
            for p in (root / "kernsight").rglob("*.py")
            if p.stat().st_size
        )
        for f in files:
            if self.choice.findText(f) < 0:
                self.choice.addItem(f)
        if self.preferred in files:
            self.choice.setCurrentText(self.preferred)
            self.preferred = None
        path = root / self.choice.currentText()
        if not path.is_file():
            return
        key = path, path.stat().st_mtime_ns
        if self.last != key:
            bar = self.view.verticalScrollBar()
            old = bar.value() if self.last and self.last[0] == path else 0
            self.view.setPlainText(path.read_text(encoding="utf-8-sig"))
            bar.setValue(old)
            self.last = key


panes = [Pane("kernsight/core/database.py"), Pane("kernsight/gui/main_window.py")]
for pane, initial in zip(panes, ["scope", "config"]):
    window.addWidget(pane)
    if pane.preferred:
        pane.choice.setCurrentText("kernsight/core/" + initial + ".py")
timer = QTimer()
timer.timeout.connect(lambda: [p.refresh() for p in panes])
timer.start(900)
window.resize(1370, 800)
window.show()
app.exec()
