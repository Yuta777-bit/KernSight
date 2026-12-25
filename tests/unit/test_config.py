from pathlib import Path

import pytest

from kernsight.core.config import load_config, resolve_local

default = Path(__file__).parents[2] / "config.yaml"


def test_defaults():
    config = load_config(default)
    assert config.application.offline
    assert not config.application.resume
    assert resolve_local(default.parent, config.paths.scope).is_file()


@pytest.mark.parametrize(
    "old,new",
    [
        ("offline: true", "offline: false"),
        ("true", '"true"'),
        ("2", "0"),
        ("INFO", "verbose"),
        ("jsonl", "json"),
        ("csv", "xml"),
        ("resume", "unknown"),
        ("scope.txt", "../scope.txt"),
        ("scope.txt", "C:/scope.txt"),
        ("scope.txt", "NUL"),
        ("reports: reports", "reports: scope.txt"),
        ("50", "999"),
        ("crimson", "blue"),
        ("application:", "application: {}\napplication:"),
        ("50", "!!int 50"),
        ("50", "&x 50"),
        ("50", "[" * 10 + "]" * 10),
        ("50", "["),
        ("50", "a" * 65536),
    ],
)
def test_reject(tmp_path, old, new):
    path = tmp_path / "config.yaml"
    path.write_text(default.read_text().replace(old, new), encoding="utf8")
    with pytest.raises(ValueError):
        load_config(path)


def test_missing(tmp_path):
    with pytest.raises(ValueError, match="missing.yaml"):
        load_config(tmp_path / "missing.yaml")


@pytest.mark.parametrize("value", ["yes", "on", "1", "true\noffline: false"])
def test_strict_boolean(tmp_path, value):
    path = tmp_path / "config.yaml"
    path.write_text(default.read_text().replace("true", value))
    with pytest.raises(ValueError):
        load_config(path)


def test_escape(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "resolve", lambda self: tmp_path.parent)
    with pytest.raises(ValueError, match="escapes"):
        resolve_local(tmp_path, "link")
