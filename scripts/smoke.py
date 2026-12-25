"""Smoke test the bundled CLI without touching a user's workspace."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

base = Path("dist/KernSight").resolve()
exe = base / ("kernsight.exe" if sys.platform == "win32" else "kernsight")
with TemporaryDirectory() as temp:
    env = dict(os.environ, KERNSIGHT_HOME=temp)
    for args in (
        ["--version"],
        ["--help"],
        ["init", "Example", "--scope", "examples/scope.txt"],
        ["import", "1", "examples/sample_datasets/reviews.jsonl", "--dry-run"],
        ["doctor"],
    ):
        subprocess.run([str(exe), *args], env=env, check=True, timeout=45)
