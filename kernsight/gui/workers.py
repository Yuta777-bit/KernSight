from PySide6.QtCore import QThread, Signal

from ..core.database import Store
from ..core.logger import event


class Job(QThread):
    progress = Signal(int)

    def __init__(self, root, fn):
        super().__init__()
        self.root = root
        self.fn = fn
        self.error = None
        self.result = None

    def run(self):
        store = None
        try:
            store = Store(self.root)
            self.result = self.fn(store, self)
        except Exception as exc:  # noqa: BLE001 - report to the GUI thread
            self.error = str(exc)
            if store:
                event(store.log, "Background operation failed", error=exc)
        finally:
            if store:
                store.close()
