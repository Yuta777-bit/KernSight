$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot\.."
python scripts/icon.py
if ($LASTEXITCODE) {throw "Icon generation failed"}
python -m PyInstaller --noconfirm packaging/kernsight.spec
if ($LASTEXITCODE) {throw "Bundle failed"}
python scripts/smoke.py
if ($LASTEXITCODE) {throw "CLI smoke failed"}
python scripts/package_windows.py
if ($LASTEXITCODE) {throw "Packaging failed"}
