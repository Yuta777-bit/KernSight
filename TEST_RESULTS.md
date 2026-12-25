# Windows verification · December 25, 2026

Python 3.11.0, AMD64, PySide6 Essentials 6.10.3, PyInstaller 6.22.3, Inno Setup 6.7.3. Windows only. No CI run, Linux test or signing performed.

The original 65-test phase 1–3 suite passed. The expanded final source suite passed 83 tests in 16.82 seconds. Core statement coverage was 96% across 467 statements. Scope and configuration each measured 100%, database and logging 94%, pipeline 93% and backup 92%. GUI and CLI are outside this coverage denominator. The GUI test opens all nine pages, toggles the sidebar and verifies worker completion. It does not simulate every user interaction. Ruff and pip check passed.

The frozen CLI passed version, help, initialization, dry-run import and diagnostics. The dry run processed two example records and rejected the excluded one. The native Windows desktop smoke test found the expected window after 3.437 seconds and closed the isolated process cleanly. PyInstaller reported a missing optional tzdata hidden import. UTC timestamps worked in these tests.

Inno Setup compiled the per-user installer. The smoke test installed into a unique test folder, ran the installed version, created a temporary project, verified integrity and removed the test installation. ZIP CRC validation passed. Both SHA-256 entries were independently rechecked with Get-FileHash. No live data was used.

## Reproduction

Run in KernSight with the development environment activated. The installer test modifies the current user's installed programs temporarily. It skips existing installations.

```powershell
python -m pip install -r requirements-dev.txt
python -m pip check
ruff check kernsight scripts tests
python scripts/run_tests.py
python scripts/benchmark.py
python scripts/preview.py
python scripts/icon.py
python -m PyInstaller --noconfirm packaging/kernsight.spec
python scripts/smoke.py
python scripts/smoke_desktop.py
python scripts/package_windows.py
python scripts/test_install.py
Get-FileHash dist/*.exe,dist/*.zip -Algorithm SHA256
```

The local PowerShell policy blocked the script wrapper. Direct invocation of the build tools succeeded without a policy change. See PERFORMANCE.md for timing limits.
