from pathlib import Path

from kernsight.core.config import load_config, resolve_local
from kernsight.core.scope import Policy


def test_shipped_policy(monkeypatch, tmp_path):
    root = Path(__file__).resolve().parents[2]
    monkeypatch.chdir(tmp_path)
    config = load_config(root / "config.yaml")
    assert (
        not Policy.load(resolve_local(root, config.paths.scope))
        .decide("example.org")
        .allowed
    )
    assert not list(tmp_path.iterdir())
