# Security boundaries

This software processes local manual review data. No telemetry, automated external lookups, external scanner launches or submissions are part of the application. Scope matches do not establish authorization. Only an explicit user action sets a manual verification state.

Choose trusted local paths. Avoid network mounts and directories writable by others. Scope rules, screenshots, notes, reports, database snapshots and settings are plaintext. Protect them with OS permissions. Use only trusted local SQLite backups. Keep independent copies of data before upgrading. Filesystem validation does not eliminate races with other processes.

The default configuration denies all hosts. Validate scope after editing. Older stored history remains available even after a policy becomes more restrictive. Verify report recipients and redact sensitive content before sharing.

Build tools install dependencies from external sources. This is separate from runtime behavior. Local development binaries are unsigned.
