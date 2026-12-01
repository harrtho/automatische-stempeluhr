# Automatische StempelUhr

[![CI](https://github.com/harrtho/automatische-stempeluhr/actions/workflows/ci.yml/badge.svg)](https://github.com/harrtho/automatische-stempeluhr/actions/workflows/ci.yml)

A library to read the backup file of the [iOS App](https://apps.apple.com/app/id1069297398) [Automatische StempelUhr](https://stempeluhr.io)

## Installation

The package is not published yet, so install it from git:

```
pip install git+https://github.com/harrtho/automatische-stempeluhr
```

Requirements: Python 3.11 or newer. The library has no runtime dependencies.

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

`Backup.from_file(path)` does the same as `load_backup`. `Backup.from_json(text)`
parses a JSON string or bytes, `Backup.from_dict(data)` an already parsed object.

## Read-only, no evaluation

The library is strictly read-only: it never writes or modifies a backup. It also
does not evaluate anything (no durations, overtime or target hours). Consumers
do the calculations on the parsed data.

## Model overview

`Backup` is an immutable object. Its collections are tuples in file order
(nothing is sorted):

| Attribute | Entries |
| --- | --- |
| `info` | scalar metadata (`BackupInfo`) |
| `jobs`, `work_plans`, `absences`, `absence_types` | `Job`, `WorkPlan`, `Absence`, `AbsenceType` |
| `timers` | `Timer`, work timers and pauses in one flat list |
| `locations`, `contingents`, `preferences`, `migrations` | `Location`, `Contingent`, `Preference`, `Migration` |
| `tags`, `day_data`, `export_definition_templates`, `scheduled_notifications`, `overtimes` | raw, read-only records (`RawRecord`) |

Lookups return `None` when nothing matches; for duplicates the first entry in
file order wins:

```python
job = backup.job(backup.jobs[0].job_id)
location = backup.location("no-such-id")  # None
absence_type = backup.absence_type("Holiday", backup.jobs[0].job_id)
preference = backup.preference("preference.a")  # global; pass job_id for a job's
```

Per-job views and kind views keep the file order:

```python
from stempeluhr import TimerKind

job_id = backup.jobs[0].job_id
timers = backup.timers_for_job(job_id)
plans = backup.work_plans_for_job(job_id)
absences = backup.absences_for_job(job_id)
work = backup.work_timers  # TimerKind.TIMER
pauses = backup.pause_timers  # TimerKind.PAUSE
assert all(t.kind is TimerKind.TIMER for t in work)
```

## Typed preferences

A preference value is a JSON-encoded string. `value` is the raw string, `decoded`
the decoded JSON. The accessors check the type and raise `InvalidValueError`
(path `value`) on a mismatch:

```python
preference = backup.preference("preference.a")
if preference is not None:
    print(preference.as_bool())
```

`as_bool`, `as_int`, `as_float` and `as_str` exist. A JSON boolean is never
accepted as a number, `as_int` rejects `1.0`, and `as_float` accepts an integer
and returns it as float. Known preference keys are not interpreted.

## Time-range queries

`timers_between(start, end)` selects the timers whose start lies in the
half-open range `[start, end)`, in file order. Both bounds must be
timezone-aware (a naive datetime raises `ValueError`); `job_id` and `kind` can
narrow the result. A range with `start >= end` is empty.

```python
from datetime import UTC, datetime

march = backup.timers_between(
    datetime(2026, 3, 1, tzinfo=UTC),
    datetime(2026, 4, 1, tzinfo=UTC),
    job_id=backup.jobs[0].job_id,
    kind=TimerKind.TIMER,
)
running = backup.running_timers()  # timers without an end
```

Overlap is left to the consumer: a timer overlaps the range if `t.start < end`
and either `t.end is None` or `t.end > start`.

## Net working time

The library does not calculate durations. This function can be copied into a
consumer script:

```python
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from stempeluhr import Backup, TimerKind


def net_working_time(
    backup: Backup, job_id: str, start: datetime, end: datetime
) -> timedelta:
    """Net time of the finished work timers that start in [start, end)."""
    pauses = [
        (t.start, t.end)
        for t in backup.timers_for_job(job_id)
        if t.is_pause and t.end is not None
    ]
    total = timedelta()
    for timer in backup.timers_between(start, end, job_id=job_id, kind=TimerKind.TIMER):
        if timer.end is None:  # still running
            continue
        total += timer.end - timer.start
        for pause_start, pause_end in pauses:
            overlap = min(timer.end, pause_end) - max(timer.start, pause_start)
            total -= max(overlap, timedelta())
    return total


berlin = ZoneInfo("Europe/Berlin")
march_net = net_working_time(
    backup,
    backup.jobs[0].job_id,
    datetime(2026, 3, 1, tzinfo=berlin),
    datetime(2026, 4, 1, tzinfo=berlin),
)
```

Check that these choices fit your evaluation:

- A work timer counts completely in the range in which it starts, even if it ends
  later.
- Only the part of a pause that overlaps a work timer is subtracted.
- Work timers of a job are assumed not to overlap each other, and neither are its
  pauses.
- Running timers, running pauses and timers of unknown kind are ignored.

Pass bounds in your local time zone, so that days and months begin at local
midnight. On Windows, `zoneinfo` needs the `tzdata` package.

## Copying and serializing

`Backup` and all models can be pickled, deep-copied and converted with
`dataclasses.asdict`. Only unpickle data you trust.

`asdict` keeps datetimes, enumerations and the read-only mappings (such as
`extra`) as they are, so JSON needs a converter:

```python
import dataclasses
import json
from collections.abc import Mapping
from datetime import datetime
from enum import Enum


def to_jsonable(value):
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    raise TypeError(f"cannot serialize {type(value).__name__}")


record = dataclasses.asdict(backup.timers[0])
text = json.dumps(record, default=to_jsonable)
```

## Limiting the input size

A backup is read completely into memory. To refuse oversized input, for example
an upload, pass `max_bytes` to `load_backup`, `Backup.from_file` or
`Backup.from_json`:

```python
from stempeluhr import BackupFileError

try:
    backup = load_backup("backup.json", max_bytes=10_000_000)
except BackupFileError:
    print("file is too large or unreadable")
```

For files the size is checked and at most `max_bytes + 1` bytes are read, so a
growing file cannot exceed the limit. A string is measured by its UTF-8 size.
The default is no limit. A `max_bytes` that is not a positive `int` raises
`TypeError` or `ValueError`.

## Errors

All errors derive from `BackupError`. `BackupFileError` means the file cannot be
read, is too large, or is not valid UTF-8/JSON; `BackupFormatError` (with the
subclasses `MissingFieldError`, `InvalidValueError` and
`UnresolvedReferenceError`) means the content has an unexpected structure and
carries the `path` of the problem. Messages never contain values from the
backup.

```python
from stempeluhr import Backup, BackupError, BackupFormatError

try:
    Backup.from_json('{"os": 1}')
except BackupFormatError as error:
    print(error.path)  # prints: os (the location, never the value)
except BackupError:
    print("not a readable backup")
```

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

## Development

The project uses [uv](https://docs.astral.sh/uv/).

```
uv sync                       # create the environment, generate _version.py
uv run pytest                 # tests
uv run ruff format --check .  # formatting (drop --check to apply)
uv run ruff check .           # lint
uv run mypy                   # strict type check
uv build                      # sdist and wheel
```

Tests use synthetic data only. GitHub Actions runs the same checks on Python
3.11 to 3.15 and checks the built distribution.

### Publishing

The version comes from the Git tag, so commit all changes and tag the release
before building. Publishing needs an API token in the `UV_PUBLISH_TOKEN`
environment variable. PyPI and TestPyPI use separate tokens.

```sh
git tag -a v0.1.0 -m "v0.1.0"
uv build --clear                  # remove old files from dist/ and build
uv run --only-group publish twine check --strict dist/*
uv publish --index testpypi       # optional test upload
uv publish                        # upload to PyPI
git push origin v0.1.0
```
