# Limitations

- This development build handles local defensive review records. The five reconnaissance inventory pages and scanner-specific import integrations are excluded. No asset discovery, network checks or vulnerability verification is performed.
- Scope uses ASCII multi-label domains. The policy API accepts supplied DNS evidence. The review file format does not consume DNS, URL or scanner metadata. Timestamp and severity fields are reported text.
- Each import keeps the first occurrence of a normalized host and check. Review states and notes are specific to a run. Older records remain stored, but the Findings view shows only the latest completed observation per key. Scope changes do not erase historical records.
- Use one writer at a time. Run IDs indicate creation order. Interrupted jobs require manual source selection, reread the file to the checkpoint and reject changes to the policy or file. Configuration concurrency, auto-resume, scheduled backup and default export directories are not active.
- Report generation, JSON arrays, uniqueness tracking and comparisons can use memory proportional to the dataset. Filtering, summaries and thumbnails can still block the UI. Sorting applies within a page. Preview truncates long reports. PDF uses a basic font with limited Unicode support.
- Backups contain only SQLite data and image references. Save screenshots and YAML separately. Project deletion leaves image files on disk. The initial schema has no historical migration path. Use a trusted workspace and trusted snapshots only.
- Database errors and file failures may leave incomplete output files. Export to a new path after correcting the problem. Do not rely on automatic corruption repair or complete diagnostic logging of command-line errors.
- Packaging and timing results are local observations. Linux builds, code signing, automatic release publication and full cross-platform acceptance are outstanding. Do not deploy as a production release.
