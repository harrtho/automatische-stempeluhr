# Automatische StempelUhr

A library to read the backup file of the [iOS App](https://apps.apple.com/app/id1069297398) [Automatische StempelUhr](https://stempeluhr.io)

## Installation

```
pip install git+https://github.com/harrtho/automatische-stempeluhr
```

The library has no runtime dependencies and needs Python 3.11 or newer.

## Quick start

```python
from stempeluhr import load_backup

backup = load_backup("backup.json")
backup.validate()  # optional: raises UnresolvedReferenceError on dangling references

for job in backup.jobs:
    print(job.name)
    for timer in backup.timers_for_job(job.job_id):
        if timer.is_running:
            print("running since", timer.start)
```

Collections are tuples in file order. Lookups such as `backup.job(job_id)`,
`backup.location(location_id)`, `backup.absence_type(label, job_id)` and
`backup.preference(key, job_id)` return `None` when nothing matches.

## Read-only, no evaluation

The library is strictly read-only: it never writes or modifies a backup. It also
does not evaluate anything (no durations, overtime or target hours). Consumers
do the calculations on the parsed data.

## Errors

All errors derive from `BackupError`. `BackupFileError` means the file cannot be
read or is not valid UTF-8/JSON; `BackupFormatError` (with the subclasses
`MissingFieldError`, `InvalidValueError` and `UnresolvedReferenceError`) means
the content has an unexpected structure and carries the `path` of the problem.
Messages never contain values from the backup.

## Lenient schema

- Unknown keys are kept in the `extra` mapping of the respective model (or of `Backup`).
- Unknown enum values become `UNKNOWN`; the raw string stays available on the model.
- `tags`, `dayData`, `exportDefinitionTemplates`, `scheduledNotifications` and
  `overtimes` are not modelled and are kept as raw, read-only records.
- References between entries are only checked by `Backup.validate()`.

## Unconfirmed semantics

These values are exposed as found in the file; their meaning is not confirmed:

- the unit of a work plan's `startOfDay`
- a `strainLevel` of `-1`
- the `end` times of absences (a day may end at `23:59:59` or `23:59:00`)
- absences with `isUTC` set to false
