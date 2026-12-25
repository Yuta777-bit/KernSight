from typer.testing import CliRunner

from kernsight.cli import app


def test_cli(tmp_path, monkeypatch):
    monkeypatch.setenv("KERNSIGHT_HOME", str(tmp_path / "home"))
    runner = CliRunner()

    def call(*args):
        result = runner.invoke(app, list(map(str, args)))
        assert result.exit_code == 0, (result.output, result.exception)
        return result.output

    assert "1.0.0" in call("--version")
    assert "resume" in call("--help")
    scope = tmp_path / "scope.txt"
    scope.write_text("example.org")
    call("init", "Test", "--scope", scope)
    call("validate", scope, "example.org")
    call("import", 1, scope, "--dry-run")
    call("doctor")
    assert "Test" in call("status")
    call("backup", tmp_path / "backup.sqlite")
    call("restore", tmp_path / "backup.sqlite", tmp_path / "copy")
