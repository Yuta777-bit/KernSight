import json

import pytest

from kernsight.core.backup import backup, restore
from kernsight.core.database import Store, initialize
from kernsight.core.pipeline import process


@pytest.fixture
def workspace(tmp_path):
    initialize(tmp_path)
    s = Store(tmp_path)
    s.create("One", "example.org")
    s.create("Two", "example.org")
    yield s
    s.close()


def test_single_project(workspace, tmp_path):
    s = workspace
    path = tmp_path / "sample.txt"
    path.write_text("example.org")
    for p in (1, 2):
        process(s, p, path, False)
    snap = tmp_path / "one.bak"
    backup(s, snap, 1)
    restore(snap, tmp_path / "restored")
    other = Store(tmp_path / "restored")
    assert other.records(1) == s.records(1)
    assert other.rows("SELECT name FROM projects") == [{"name": "One"}]
    assert not other.records(2)
    other.close()


def test_changed_file(workspace, tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("example.org")
    token = process(workspace, 1, path)["token"]
    path.write_text("private.example.org")
    with pytest.raises(ValueError):
        process(workspace, 1, path, False, expected=token)
    assert not workspace.rows("SELECT * FROM runs")


def test_log_redaction(workspace, tmp_path):
    path = tmp_path / "sample.jsonl"
    path.write_text('{"host":"other.example.org","check":"PRIVATE-CONTENT"}')
    process(workspace, 1, path, False)
    data = (tmp_path / "logs/events.jsonl").read_text()
    assert "PRIVATE-CONTENT" not in data
    assert any(
        json.loads(line)["reason"] == "no matching allow rule"
        for line in data.splitlines()
    )


def test_no_overwrite(workspace, tmp_path):
    path = tmp_path / "existing"
    path.write_text("existing")
    with pytest.raises(FileExistsError):
        backup(workspace, path)
    assert path.read_text() == "existing"
