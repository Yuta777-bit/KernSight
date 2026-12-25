"""Per-user Inno Setup smoke test. Never replace an existing installation."""

import os
import subprocess
import uuid
import winreg
from pathlib import Path

key = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall\AnujKumarSharma.KernSight_is1"
)


def installed():
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for flag in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | flag):
                    return True
            except FileNotFoundError:
                continue
    return False


if installed() or (Path(os.environ["LOCALAPPDATA"]) / "Programs/KernSight").exists():
    raise SystemExit("Skipped because an existing installation was found")
folder = Path("build").resolve() / ("smoke-" + uuid.uuid4().hex)
folder.mkdir()
target = folder / "app"
installer = Path("dist/KernSight-Setup-Windows-x64.exe").resolve()
options = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
subprocess.run(
    [
        str(installer),
        *options,
        "/CURRENTUSER",
        "/NOICONS",
        "/TASKS=",
        f"/GROUP={folder.name}",
        f"/DIR={target}",
    ],
    check=True,
    timeout=180,
)
try:
    env = dict(os.environ, KERNSIGHT_HOME=str(folder / "workspace"))
    for args in (["--version"], ["init", "Local"], ["doctor"]):
        subprocess.run(
            [str(target / "kernsight.exe"), *args], env=env, check=True, timeout=60
        )
finally:
    subprocess.run([str(target / "unins000.exe"), *options], check=True, timeout=180)
if installed() or (target / "kernsight.exe").exists():
    raise RuntimeError("Uninstallation incomplete")
print("Installation and removal passed")
