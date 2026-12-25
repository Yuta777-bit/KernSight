import functools
import json
from pathlib import Path

import typer
from rich.console import Console

from .core import backup as snapshots
from .core.database import Store, home, initialize
from .core.pipeline import compare, process
from .core.scope import Policy
from .reporting.export import export, finding
from .version import __version__

app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)
console = Console(markup=False)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, version: bool = typer.Option(False, "--version")):
    """K E R N S I G H T  |  Offline review workspace"""
    console.print("|<   K E R N S I G H T   /   " + __version__, style="bold #DC2626")
    if version:
        raise typer.Exit()
    if not ctx.invoked_subcommand:
        console.print(ctx.get_help())


def command(name):
    def wrap(fn):
        @functools.wraps(fn)
        def run(*args, **kw):
            try:
                result = fn(*args, **kw)
                if result is not None:
                    console.print_json(json.dumps(result, default=str))
            except Exception as exc:
                console.print(str(exc), style="red")
                raise typer.Exit(1) from exc

        return app.command(name)(run)

    return wrap


@command("init")
def init(name: str, scope: Path | None = None):
    initialize(home())
    return {
        "project": Store().create(
            name, scope.read_text(encoding="utf-8-sig") if scope else None
        )
    }


@command("validate")
def validate(scope: Path, host: str):
    from dataclasses import asdict

    return asdict(Policy.load(scope).decide(host))


@command("status")
def status():
    store = Store()
    return {
        "projects": store.rows("SELECT id,name,archived FROM projects"),
        "runs": store.rows(
            "SELECT project,id,state,checkpoint,rejected FROM runs ORDER BY id DESC LIMIT 50"
        ),
    }


@command("import")
def ingest(project: int, path: Path, dry_run: bool = False, complete: bool = False):
    s = Store()
    preview = process(s, project, path)
    token = preview.pop("token")
    if dry_run:
        return preview
    console.print_json(json.dumps(preview))
    if not typer.confirm("Commit these review records?"):
        return
    result = process(s, project, path, False, complete, expected=token)
    result.pop("token")
    return result


@command("resume")
def resume(project: int, run: int, path: Path, dry_run: bool = False):
    result = process(Store(), project, path, dry_run, resume=run)
    result.pop("token", None)
    return result


@command("diff")
def diff(project: int, first: int, second: int, output: Path | None = None):
    result = compare(Store(), project, first, second)
    if output:
        export(output, [result])
    return result


@command("report")
def report(project: int, output: Path, dry_run: bool = False):
    s = Store()
    name = s.project(project)["name"]
    items = [finding(name, r) for r in s.records(project, limit=-1)]
    if dry_run:
        return items
    export(output, items)


@command("doctor")
def doctor():
    return Store().doctor()


@command("backup")
def backup(output: Path, project: int | None = None):
    snapshots.backup(Store(), output, project)


@command("restore")
def restore(snapshot: Path, destination: Path):
    snapshots.restore(snapshot, destination)


@command("gui")
def gui():
    from .app import launch

    launch()
