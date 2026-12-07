# Changelog

All notable changes to this library are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

## 0.1.0 - 2026-12-07

First release.

### Added

- Read a backup of the iOS app Automatische StempelUhr with `load_backup`,
  `Backup.from_file`, `Backup.from_json` or `Backup.from_dict`, optionally with
  a size limit (`max_bytes`).
- Immutable, typed models for jobs, work plans, absences and their types, work
  timers and pauses, locations, contingents, preferences and migrations.
- Unknown keys and unknown enumeration values are kept instead of rejected.
  Collections of unknown shape are available as read-only records.
- Lookups by ID, views per job and per kind of timer, `timers_between` for a
  time range and `running_timers`.
- Checked access to preference values with `as_bool`, `as_int`, `as_float` and
  `as_str`.
- `Backup.validate` to find references to missing entries.
- A family of exceptions below `BackupError`, whose messages hold no values of
  the backup.
- Type information (`py.typed`), support for Python 3.11 and newer, and no
  runtime dependencies.
