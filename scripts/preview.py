"""Render the local desktop UI against the shipped example with no user data."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

os.environ["QT_QPA_PLATFORM"] = "offscreen"
start = perf_counter()
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from kernsight.core.database import Store, initialize
from kernsight.core.pipeline import process
from kernsight.gui.main_window import Window

app = QApplication([])
for name in ("segoeui", "segoeuib", "seguisb"):
    QFontDatabase.addApplicationFont(f"C:/Windows/Fonts/{name}.ttf")
app.setStyleSheet(Path("kernsight/resources/themes/crimson.qss").read_text())
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    initialize(root)
    s = Store(root)
    p = s.create("Example review", Path("examples/scope.txt").read_text())
    process(s, p, Path("examples/sample_datasets/reviews.jsonl"), False)
    window = Window(s)
    window.show()
    app.processEvents()
    print("First offscreen render", perf_counter() - start)
    QTest.qWait(220)
    assert window.grab().save("dist/preview.png")
    for i in range(window.nav.count()):
        t = perf_counter()
        while window.job:
            QTest.qWait(10)
        t = perf_counter()
        window.nav.setCurrentRow(i)
        app.processEvents()
        print(window.heading.text(), round((perf_counter() - t) * 1000, 1))
    while window.job:
        QTest.qWait(10)
    window.close()
    s.close()
