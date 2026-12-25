# K E R N S I G H T

Intelligence begins with visibility.

CREATED BY ANUJ KUMAR SHARMA

Version 1.0.0 development build for local defensive review. Windows x64 and Linux x86_64 are the intended targets. Read KNOWN_ISSUES.md before using real data.

## Start on Windows

Extract the entire portable ZIP before running KernSightDesktop.exe. Keep the adjacent _internal directory. Alternatively run the per-user installer. Remove the installed version in Windows Settings or delete the extracted portable directory. Neither removes your workspace. The CLI executable is kernsight.exe in the application directory. No PATH changes are made.

## Source installation

In the KernSight directory on Windows

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\kernsight.exe gui
```

On Linux create a virtual environment using python3.11 -m venv .venv then use .venv/bin/python -m pip install -e . and .venv/bin/kernsight gui. A working graphical session and Qt platform libraries are required.

## Desktop walkthrough

1. Choose **+ Project**. Projects initially use the workspace scope file, which denies all hosts by default.
2. In **Scope Manager**, load examples/scope.txt and save the policy. Enter a host to preview a decision. Leaving this page discards unsaved edits.
3. Use **Findings → Import** to preview examples/sample_datasets/reviews.jsonl. The example has one allowed documentation review and one excluded entry. Commit only after reviewing the preview. Mark a snapshot complete only if it covers the entire project. Rejections automatically prevent complete status.
4. Select a row in Findings. Review notes, set a manual state, attach a local image or preview an individual report. The Reports page exports all matching latest observations. Choose a new filename ending in .json, .md, .csv or .pdf.
5. Use Run History to resume an interrupted operation with the same unchanged file and policy. Compare two completed runs from the same scope. Absence is reported only when the later snapshot is complete. Current review lists retain earlier observations if no replacement exists.
6. Projects offers database backup for one project or all projects. Copy screenshots and settings separately. Restore creates an independent workspace. Close the app, set KERNSIGHT_HOME to the new directory and relaunch to use it.

## CLI example

Run in an activated environment from the project root. Substitute your project and run IDs from status.

```text
kernsight --help
kernsight --version
kernsight init Example --scope examples/scope.txt
kernsight validate examples/scope.txt example.org
kernsight status
kernsight import 1 examples/sample_datasets/reviews.jsonl --dry-run
kernsight import 1 examples/sample_datasets/reviews.jsonl
kernsight report 1 review.md
kernsight doctor
kernsight backup snapshot.sqlite --project 1
kernsight restore snapshot.sqlite restored-workspace
kernsight gui
```

Use kernsight resume --help and kernsight diff --help for checkpoint and comparison arguments. Preview operations do not insert project data. Paths are relative to the current working directory for CLI inputs. The default workspace is .kernsight under the user's home directory. Set KERNSIGHT_HOME before launch to select another trusted local directory.

## Inputs and policies

JSON objects, JSON arrays, JSONL and CSV use required fields host and check. Optional fields are severity, title, timestamp and screenshot. All are strings. CSV must have headers. Plain UTF-8 text takes one host per line and creates a manual review entry. Screenshots are relative to the project's numeric subfolder in the configured screenshots directory. Imports accept up to 16 MB for JSON or 128 MB for the other formats. The first row for a normalized host and check wins within a run. Later imports get a new unverified state. The source file remains untouched.

Scope files use one ASCII domain, wildcard such as *.example.org, IP literal or CIDR per line. Wildcards match descendants only. Use # exclude: before an exclusion and ## for comments. Malformed rules invalidate the policy. Supplied DNS evidence is available in the Policy.decide library interface only. A decision is not authorization.

## Development

Install requirements-dev.txt into the virtual environment. Run python scripts/run_tests.py and python scripts/benchmark.py. On Windows, python scripts/watch.py opens a read-only live code viewer using Tk. python scripts/preview.py renders the synthetic dashboard to dist/preview.png. See REQUIREMENTS.md and TEST_RESULTS.md for traceability and measurements.

Pydantic and PyYAML validate inputs and configuration. SQLite stores project data. PySide6 Essentials provides native Qt widgets. Typer and Rich implement the CLI. ReportLab generates PDFs. Pillow validates images. psutil supplies diagnostics. pytest, pytest-qt and pytest-cov test the application. Ruff checks code style and PyInstaller packages the runtime.

## Packaging

Build on the target operating system. Use an activated development environment and run scripts/build_windows.ps1 with Inno Setup 6 installed. Linux builds use bash scripts/build_linux.sh with Ruby fpm, rpm and appimagetool. Manual GitHub Actions runs build and upload artifacts. No remote release is created.

For a tested local Linux build, install the deb on Debian derivatives using sudo apt install ./dist/kernsight-1.0.0.deb and remove using sudo apt remove kernsight. For Fedora use sudo dnf install ./dist/kernsight-1.0.0.rpm and sudo dnf remove kernsight. Portable builds extract into a user directory. Run KernSightDesktop there. AppImage requires executable permission and may require FUSE. Delete the portable folder or AppImage to uninstall. Qt may require libxcb-cursor, libxkbcommon, OpenGL and EGL. Verify on each distribution before deployment.

Builds are unsigned. Public distribution requires dependency license review, a trusted code-signing certificate, protected signing keys and timestamping. Sign executables before installer generation, sign the installer and regenerate checksums. Review and pin external CI build tools first.
