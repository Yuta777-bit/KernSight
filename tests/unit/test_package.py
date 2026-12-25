from importlib.metadata import version

from kernsight.version import __version__


def test_distribution():
    assert version("kernsight") == __version__ == "1.0.0"
