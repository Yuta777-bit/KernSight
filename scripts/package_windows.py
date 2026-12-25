"""Package an already built and tested PyInstaller folder on Windows."""

import hashlib
import os
import subprocess
import zipfile
from pathlib import Path

dist = Path("dist")
bundle = dist / "KernSight"
compiler = next(
    p
    for p in (
        Path(os.environ["LOCALAPPDATA"]) / "Programs/Inno Setup 6/ISCC.exe",
        Path("C:/Program Files (x86)/Inno Setup 6/ISCC.exe"),
    )
    if p.exists()
)
portable = dist / "KernSight-Portable-Windows-x64.zip"
setup = dist / "KernSight-Setup-Windows-x64.exe"
for doc in (
    "README.md",
    "SECURITY.md",
    "KNOWN_ISSUES.md",
    "LICENSE",
    "examples/scope.txt",
    "examples/sample_datasets/reviews.jsonl",
):
    target = bundle / doc
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(Path(doc).read_bytes())
subprocess.run([str(compiler), "/Q", "packaging/windows/installer.iss"], check=True)
with zipfile.ZipFile(portable, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
    for path in bundle.rglob("*"):
        if path.is_file():
            archive.write(path, path.relative_to(dist))
with zipfile.ZipFile(portable) as archive:
    if archive.testzip() is not None:
        raise RuntimeError("ZIP integrity failure")
with (dist / "SHA256SUMS").open("w", encoding="ascii", newline="\n") as out:
    for file in (portable, setup):
        with file.open("rb") as stream:
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        print(checksum, file.name)
        out.write(f"{checksum}  {file.name}\n")
