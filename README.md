# Automatische StempelUhr

[![CI](https://github.com/harrtho/automatische-stempeluhr/actions/workflows/ci.yml/badge.svg)](https://github.com/harrtho/automatische-stempeluhr/actions/workflows/ci.yml)

A library to read the backup file of the [iOS App](https://apps.apple.com/app/id1069297398) [Automatische StempelUhr](https://stempeluhr.io)

**[Documentation](https://xdevcloud.de/automatische-stempeluhr/)**: guides with
examples, the backup file format and the API reference.
What changed between versions is listed in the
[changelog](https://xdevcloud.de/automatische-stempeluhr/changelog.html).

## Installation

```
pip install automatische-stempeluhr
```

or, in a project managed with [uv](https://docs.astral.sh/uv/):

```
uv add automatische-stempeluhr
```

The package you import is `stempeluhr`.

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

Build the documentation, with warnings as errors, into `docs/_build/html`. The
build fetches the Python inventory for cross-references, so it needs network
access:

```
uv run --group docs sphinx-build -n -W --keep-going -b html docs docs/_build/html
```

Tests use synthetic data only; they also run the example scripts of the
documentation. GitHub Actions runs the same checks on Python 3.11 to 3.15,
checks the built distribution and builds the documentation.

### Publishing the documentation

Pushing a final release tag (`vX.Y.Z`) to GitHub publishes the documentation to
a server with rsync over SSH, after all CI jobs succeeded. Pre-release tags and
other tags publish nothing. The release steps are listed under
[Publishing](https://github.com/harrtho/automatische-stempeluhr#publishing).
The tag has to reach the GitHub repository; pushing it to another remote
publishes nothing. With a remote named `github`:

```sh
git push github v0.1.0
```

The last deploy run wins, whatever its version: running the workflow of an older
tag again puts the older documentation back.

The deploy job uses the GitHub environment `docs`. Set it up in this order,
before you push the first release tag:

1. Create the environment `docs` in the repository settings under
   "Environments".
2. Limit its deployment branches and tags to tags matching `v*`.
3. Only then store the secrets below in the environment.

Do this first: as far as we know, GitHub creates a missing environment on the
first workflow run that names it, without any protection. Keep no `DOCS_SSH_*`
repository secrets, which every workflow of the repository could read, whatever
the rules of the environment say.

The secrets:

| Secret | Content |
| --- | --- |
| `DOCS_SSH_KEY` | private key of the deploy user, without passphrase |
| `DOCS_SSH_KNOWN_HOSTS` | `known_hosts` lines of the server |
| `DOCS_SSH_HOST` | host name of the server |
| `DOCS_SSH_USER` | name of the deploy user |
| `DOCS_SSH_PATH` | `/automatische-stempeluhr`, see below |
| `DOCS_SSH_PORT` | optional, SSH port, default 22 |

`ssh-keyscan -p <port> <host>` prints the lines for `DOCS_SSH_KNOWN_HOSTS`;
compare the fingerprints with those of the server before you store them. The
workflow accepts no other host key.

#### Server setup

The server serves `<webroot>/automatische-stempeluhr` as
`https://xdevcloud.de/automatische-stempeluhr/`. The deploy user has no home
directory and no password, and its key can only run `rrsync`. The commands are
for a Debian-like system. Replace these placeholders with your values:

| Placeholder | Meaning |
| --- | --- |
| `<deploy-user>` | name of the deploy user |
| `<webroot>` | absolute path of the directory above the documentation |
| `<keys-dir>` | directory for the authorized keys, outside any home directory |
| `<sshd-config>` | `sshd_config`, or a file that it includes |
| `<host>`, `<port>` | SSH host name and port of the server, also in the `ssh-keyscan` line above; the port is 22 unless you changed it |
| `<key-file>` | private key file on your own machine |

Create the key pair on your own machine, outside the repository. The private
key goes into `DOCS_SSH_KEY`:

```sh
ssh-keygen -t ed25519 -N "" -C docs -f <key-file>
```

On the server, as root:

```sh
apt install rsync
command -v rrsync  # the path for the key line below

# The shell must be a real one: sshd runs the forced command through it
useradd -r -M -d /nonexistent -s /bin/sh <deploy-user>

# The only directory the user owns
install -d -o <deploy-user> -g <deploy-user> -m 755 \
  <webroot>/automatische-stempeluhr

# Owned by root, so the user cannot change its own restriction
install -d -o root -g root -m 755 <keys-dir>
```

Put this single line into `<keys-dir>/<deploy-user>` (owner root, mode 644),
with your public key. Replace `/usr/bin/rrsync` if yours is elsewhere:

```
command="/usr/bin/rrsync -wo <webroot>",restrict ssh-ed25519 AAAA... docs
```

Put this into `<sshd-config>`. In `sshd_config` itself, it belongs at the end:

```
Match User <deploy-user>
    AuthorizedKeysFile <keys-dir>/%u
    AuthenticationMethods publickey
```

Check the configuration and reload SSH, keeping your session open until you know
that you can still log in:

```sh
sshd -t && systemctl reload ssh
```

If SSH uses `AllowUsers` or `AllowGroups`, add the user. If it refuses the user
as locked, run `usermod -p '*' <deploy-user>`.

#### Why the path is `/automatische-stempeluhr`

Older versions of `rrsync`, written in Perl, read every path as relative to the
directory of their command line, even with a leading `/`. The key is therefore
restricted to the parent directory, and `/automatische-stempeluhr` means
`<webroot>/automatische-stempeluhr`. File permissions keep the user from writing
elsewhere: it must own nothing else in the parent directory.

The target directory must be dedicated to this documentation: **every other file
in it is deleted** on each upload. Anything else that publishes into the parent
directory must leave it alone. To protect other directories, the last component
of `DOCS_SSH_PATH` must be `automatische-stempeluhr`, and the path may only
contain letters, digits, `.`, `_`, `-` and `/`.

A newer `rrsync` whose `rrsync -h` lists `-absolute` can be restricted to the
target directory itself. Use
`command="rrsync -wo -absolute <webroot>/automatische-stempeluhr",restrict`,
set `DOCS_SSH_PATH` to that full path, and use it in the test command below.

#### Test the upload

Do this before the first tag, and again after an upgrade of rsync on the server.
It uses the options of the workflow, so it **replaces the published
documentation** with a test page until the next deploy. On macOS, use a GNU
rsync, not `openrsync` (see `rsync --version`).

```sh
mkdir -p /tmp/docs-test && echo test > /tmp/docs-test/index.html
rsync -rlptzv --delay-updates --delete-delay --chmod=D755,F644 \
  -e "ssh -p <port> -i <key-file> -o IdentitiesOnly=yes" \
  /tmp/docs-test/ <deploy-user>@<host>:/automatische-stempeluhr/
```

`https://xdevcloud.de/automatische-stempeluhr/` then shows `test`.

### Publishing

Pushing a final release tag (`vX.Y.Z`) to GitHub runs `release.yml`, which
publishes the package to PyPI and
[the documentation](#publishing-the-documentation), after the tests, the build
and the documentation build of `ci.yml` succeeded. The version comes from the
tag.
An upload to PyPI cannot be undone, and a version number cannot be used again.

Before you tag, move the entries of "Unreleased" in `CHANGELOG.md` into a section
with the heading `## X.Y.Z - YYYY-MM-DD`, keep an empty "Unreleased" above it,
and commit this to `main`. The release stops before publishing anything if the
tagged version has no dated section with at least one entry.

```sh
git switch main
git tag -a v0.1.0 -m "v0.1.0"
git push origin main v0.1.0
git push github main v0.1.0
```

The `publish` job uses
[trusted publishing](https://docs.pypi.org/trusted-publishers/), so no API token
is stored. Before the first release:

1. On PyPI, add a trusted publisher (a "pending" one as long as the project does
   not exist) with the project name `automatische-stempeluhr`, the owner
   `harrtho`, the repository `automatische-stempeluhr`, the workflow `release.yml`
   and the environment `pypi`.
2. In the GitHub environment `pypi`, limit the deployment branches and tags to
   tags matching `v*`.

To check the distribution without publishing:

```sh
uv build --clear
uv run --only-group publish twine check --strict dist/*
```
