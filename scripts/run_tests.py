import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.exit(
    subprocess.call(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--cov=kernsight.core",
            "--cov-report=term-missing",
            "--tb=short",
        ],
        cwd=Path(__file__).resolve().parents[1],
    )
)
