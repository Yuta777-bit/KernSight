import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from .core.database import Store, home, initialize
from .gui.main_window import Window


def launch():
    app = QApplication.instance() or QApplication([])
    res = Path(__file__).parent / "resources"
    app.setStyleSheet((res / "themes/crimson.qss").read_text())
    app.setWindowIcon(QIcon(str(res / "logo/k.svg")))
    try:
        initialize(home())
        store = Store()
        window = Window(store)
    except Exception as exc:  # noqa: BLE001 - startup boundary
        QMessageBox.critical(None, "KernSight startup", str(exc))
        return

    def error(kind, value, tb):
        from .core.logger import event

        event(store.log, "Interface error", error=value)
        QMessageBox.warning(window, "Unable to complete operation", str(value))

    sys.excepthook = error
    window.show()
    app.exec()
    store.close()


if __name__ == "__main__":
    launch()
