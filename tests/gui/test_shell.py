from kernsight.core.database import Store, initialize
from kernsight.core.pipeline import process
from kernsight.gui.main_window import Window


def test_pages(tmp_path, qtbot):
    initialize(tmp_path)
    db = Store(tmp_path)
    p = db.create("Example", "example.org")
    path = tmp_path / "demo.txt"
    path.write_text("example.org")
    process(db, p, path, False)
    window = Window(db)
    qtbot.addWidget(window)
    window.show()
    for i in range(window.nav.count()):
        window.nav.setCurrentRow(i)
        qtbot.waitUntil(lambda: window.job is None)
        assert window.heading.text() == window.nav.item(i).text()
    window.toggle()
    assert window.nav.isHidden()
    result = []
    window.work(lambda s, j: s.doctor(), result.append)
    qtbot.waitUntil(lambda: bool(result))
    assert result[0]["integrity"] == "ok"
    window.close()
    db.close()
