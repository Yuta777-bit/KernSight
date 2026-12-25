# Requirements traceability

All paths below are relative to the repository. Modules named core, gui, services or reporting reside inside kernsight. All test names refer to tests/unit, tests/gui or tests/integration.

| Phase | Feature and status | Implementation | Evidence and limits |
|---|---|---|---|
|1|Package implemented|pyproject.toml, version.py|test_package.py|
|2|Offline scope implemented|core/scope.py, gui/main_window.py|test_scope.py. DNS evidence is library-only|
|3|YAML implemented|core/config.py, config.yaml|test_config.py, test_defaults.py. Some future settings inactive|
|4|Rotating structured logs implemented|core/logger.py|test_safety.py. Single-process rotation recommended|
|5|Database implemented for review data|core/database.py|test_workspace.py. Initial schema only|
|6|CLI implemented|cli.py, __main__.py|test_cli.py, scripts/smoke.py. Interactive import requires confirmation|
|7|Qt interface partial|gui/main_window.py, gui/workers.py, resources|test_shell.py. Nine pages|
|8|Project lifecycle implemented|core/database.py, core/backup.py|test_workspace.py, test_safety.py. Restores into a new workspace|
|9|Local review formats implemented|core/pipeline.py|test_workspace.py. No scanner adapters|
|10|Review dashboard partial|gui/main_window.py, Store.summary|test_reviews.py, scripts/preview.py. Reconnaissance inventories excluded|
|11|Manual review implemented|Store.review, Store.records|test_reviews.py. Previous notes retained in database|
|12|Local images implemented|services/screenshots.py|test_reviews.py. Thumbnail for selected image|
|13|Review comparison implemented|core/pipeline.py compare|test_workspace.py. Identical scope text required|
|14|Four report formats implemented|reporting/export.py|test_workspace.py. Host-level reports|
|15|Checkpoints implemented|core/pipeline.py, gui/workers.py|test_workspace.py. Manual resume with original file|
|16|Diagnostics and backups implemented|Store.doctor, core/backup.py|test_safety.py, test_shell.py. Database only|
|17|Measured, partial|scripts/benchmark.py, scripts/preview.py|PERFORMANCE.md. Large UI workloads unverified|
|18|Windows packaging|packaging/kernsight.spec, packaging/windows/installer.iss|scripts/build_windows.ps1, scripts/smoke.py. See TEST_RESULTS.md|
|19|Linux recipes only|scripts/build_linux.sh, packaging/linux|No Linux run|
|20|Automated Windows testing partial|tests, scripts/run_tests.py|TEST_RESULTS.md. Manual acceptance pending|
|21|Local documentation|README.md, SECURITY.md, KNOWN_ISSUES.md|Review before deployment|
|22|CI and packaging partial|.github/workflows/tests.yml|No hosted run, signing or publication|
