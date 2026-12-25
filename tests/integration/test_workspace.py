import json
import sqlite3

import pytest

from kernsight.core.backup import backup, restore
from kernsight.core.database import Store, initialize
from kernsight.core.pipeline import compare, process
from kernsight.reporting.export import export, finding


@pytest.fixture
def db(tmp_path):
    initialize(tmp_path)
    s = Store(tmp_path)
    s.create("Alpha", "*.example.org\nexample.org\n# exclude: private.example.org")
    yield s
    s.close()


def test_projects(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.create("alpha")
    db.change(1, "archived", 1)
    with pytest.raises(ValueError):
        db.change(1, "name", "Beta")
    db.change(1, "archived", 0)
    db.change(1, "name", "Beta")
    with pytest.raises(ValueError):
        db.delete(1, "wrong")
    db.delete(1, "Beta")
    assert not db.rows("SELECT * FROM projects")


def test_history(db, tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("example.org\nEXAMPLE.ORG\nprivate.example.org\nb.example.org")
    assert process(db, 1, path)["rejected"] == 1
    assert not db.rows("select * from runs")
    process(db, 1, path, False)
    assert len(db.records(1)) == 2
    path.write_text("example.org")
    process(db, 1, path, False)
    assert not compare(db, 1, 1, 2)["absent"]
    process(db, 1, path, False, True)
    assert len(compare(db, 1, 1, 3)["absent"]) == 1
    key = db.records(1)[0]["key"]
    db.review(1, key, "Under review", "internal note")
    assert db.records(1, state="Under review")[0]["notes"] == "internal note"
    p = db.create("Other")
    assert not db.records(p)
    with pytest.raises(ValueError):
        db.review(p, key, "Archived", "")
    snap = tmp_path / "db.bak"
    backup(db, snap)
    with pytest.raises(FileExistsError):
        backup(db, snap)
    restore(snap, tmp_path / "new")
    copy = Store(tmp_path / "new")
    assert copy.records(1) == db.records(1)
    copy.close()
    with pytest.raises(ValueError):
        restore(snap, tmp_path)


def test_resume(db, tmp_path):
    path = tmp_path / "many.txt"
    path.write_text("\n".join(f"h{i}.example.org" for i in range(1001)))
    progress = []
    assert process(
        db, 1, path, False, cancel=lambda: bool(progress), progress=progress.append
    )["paused"]
    assert progress == [500] and not db.records(1)
    scope = db.project(1)["scope"]
    db.change(1, "scope", "")
    with pytest.raises(ValueError):
        process(db, 1, path, False, resume=1)
    db.change(1, "scope", scope)
    process(db, 1, path, False, resume=1)
    assert len(db.records(1, limit=-1)) == 1001
    with pytest.raises(ValueError):
        process(db, 1, path, False, resume=1)


@pytest.mark.parametrize(
    "suffix,body",
    [
        ("csv", "host,check\nexample.org,A"),
        ("json", '[{"host":"example.org","check":"A"}]'),
        ("jsonl", 'bad\n{"host":"example.org","check":"A"}'),
    ],
)
def test_formats(db, tmp_path, suffix, body):
    path = tmp_path / ("sample." + suffix)
    path.write_text(body)
    process(db, 1, path, False)
    assert db.records(1)[0]["state"] == "Unverified"


@pytest.mark.parametrize("fmt", ["json", "csv", "md", "pdf"])
def test_report(db, tmp_path, fmt):
    path = tmp_path / "records.txt"
    path.write_text("example.org")
    process(db, 1, path, False)
    item = finding("Alpha", db.records(1)[0])
    item["Manual notes"] = "=1+1 <script>"
    output = tmp_path / ("out." + fmt)
    export(output, [item])
    assert output.stat().st_size
    if fmt == "md":
        assert "<script>" not in output.read_text()
    if fmt == "csv":
        assert "'=1" in output.read_text(encoding="utf-8-sig")
    if fmt == "pdf":
        assert output.read_bytes().startswith(b"%PDF")
    if fmt == "json":
        assert json.loads(output.read_text()) == [item]
