# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`automatische-stempeluhr` is a pure-Python library (no runtime dependencies, Python >=3.11) for reading the JSON backup file of the iOS app "Automatische StempelUhr". It is strictly read-only: it parses a backup into immutable models and offers no writing, exporting or evaluation (durations, overtime, target hours); consumers do that.

## Commands

Tooling is managed with `uv` (setuptools + setuptools-scm; the version comes from git tags and is written to `src/stempeluhr/_version.py`, which is gitignored).

- Install/sync: `uv sync` (run this first: it generates `_version.py`, which mypy needs)
- Tests: `uv run pytest` (a single module: `uv run pytest tests/test_backup.py`; a single test: `uv run pytest tests/test_backup.py::LoadingTest::test_from_dict`)
- Format: `uv run ruff format .` (check only: `uv run ruff format --check .`)
- Lint: `uv run ruff check .`
- Types: `uv run mypy` (strict, checks `src/stempeluhr` only)
- Docs: `uv run --group docs sphinx-build -n -W --keep-going -b html docs docs/_build/html` (needs network for intersphinx)
- Build distribution: `uv build`
- Check the distribution: `uv run --only-group publish twine check --strict dist/*`
- CI: `.github/workflows/ci.yml` runs `uv sync --locked`, the format check, lint, mypy and pytest on Python 3.11 to 3.15 (plus Windows on 3.14), and a build job that runs `uv build`, `twine check --strict` and imports the installed wheel in a clean venv. The format and lint checks cover `src`, `tests` and `docs`. A docs job builds the documentation with `-n -W`. `.github/workflows/release.yml` runs on final release tags (`vX.Y.Z`) pushed to GitHub: it requires a `## X.Y.Z - YYYY-MM-DD` section with an entry in `CHANGELOG.md`, calls `ci.yml` and then publishes the artifacts built there, the package to PyPI (trusted publishing, GitHub environment `pypi`, no token) and the documentation to https://xdevcloud.de/automatische-stempeluhr/ with rsync over SSH (secrets `DOCS_SSH_*` in the GitHub environment `docs`); the setup of both is in the README. Both workflows need full git history (`fetch-depth: 0`) for the version; keep the local gates in sync with it.

## Architecture

- Package `src/stempeluhr/` (src layout) with a `py.typed` marker; tests live in `tests/`.
  - `errors.py`: the `BackupError` family.
  - `_parse.py`: private validation and parsing helpers.
  - `_frozen.py`: the private read-only `FrozenMapping`.
  - `enums.py`: tolerant enumerations.
  - `models/`: one module per model group (`meta`, `job`, `absence`, `contingent`, `timer`, `workplan`, `location`, `preference`, `raw`).
  - `backup.py`: `Backup` and `load_backup`.
  - `__init__.py`: re-exports and `__all__` (sorted); `__version__` is imported from the generated `_version.py` with a fallback.
- Design: frozen slots dataclasses (`@dataclass(frozen=True, slots=True)`), tuples for collections, `FrozenMapping` for mappings of backup data. Every model has `extra` holding unknown keys. Unknown enum values map to an `UNKNOWN` member and the raw string is kept on the model. Collections of unknown shape (`tags`, `dayData`, `exportDefinitionTemplates`, `scheduledNotifications`, `overtimes`) are kept as raw, deep-frozen records. Datetimes are tz-aware UTC.
- `Preference.value` is the raw JSON string; `decoded` parses it on every access, and `as_bool/as_int/as_float/as_str` check the type (bool is not a number, `as_float` accepts ints and rejects non-finite results) and raise `InvalidValueError` with path `value`. Known preference keys are not interpreted.
- `Backup.timers_between(start, end, *, job_id=None, kind=None)` selects timers whose `start` is in the half-open range `[start, end)` in file order (aware datetimes required, `start >= end` gives an empty tuple); `running_timers()` returns timers without an end. There is deliberately no overlap query.
- Loading never checks references between entries; `Backup.validate()` is the only place that raises `UnresolvedReferenceError` for dangling references. Error messages carry a path and the value kind, never real values. Every error raised while loading is a `BackupError`, including excessive nesting (`InvalidValueError`).
- `Backup` builds read-only lookup indexes in `__post_init__` (`job`, `location`, `absence_type`, `preference`); the first duplicate wins. The indexes are slots of a base class, not dataclass fields, and `__reduce__` rebuilds them through the constructor.
- Models and `Backup` support `pickle`, `copy.copy`, `copy.deepcopy`, `dataclasses.asdict` and `dataclasses.replace` (`tests/test_serialization.py`). Do not store a `MappingProxyType` in a field, it breaks all but `replace` and `copy.copy`.
- `Backup.from_json` takes JSON text; `Backup.from_dict` and every model's `from_dict` take a parsed object.
- The loaders take an optional keyword `max_bytes` (default `None`, no limit). `from_file` checks the file size and reads at most `max_bytes + 1` bytes; an oversized input raises `BackupFileError`, an invalid limit `TypeError`/`ValueError`.
- Key quirks of the backup format: keys are camelCase, models use snake_case; the key `contigentYearEntries` is a typo in the app data and must be parsed with that spelling; the options of a `workPlans` entry are flat in the JSON but grouped into `WorkPlanOptions`; `timers` is one flat list in file order that also holds pauses (`type` is `"timer"` or `"pause"`); `exportId` becomes `job_id`/`location_id`.
- Documentation lives in `docs/` (Sphinx, furo, reStructuredText, English), written as for a package on PyPI. Every name in `__all__` needs a directive in `docs/reference/` (`tests/test_docs_reference.py`).
- Examples are scripts in `docs/examples/`; the tests pass each a backup path (`testing_your_code.py` ignores it). `tests/test_examples.py` requires: exact output on the synthetic `sample-backup.json` as stored in `docs/examples/output/`, one `# [start]` marker per script, a page that includes both script and output, and a successful run on a backup with only the required keys. The README copy of `net_working_time` must match its example.
- Tests use the synthetic builders in `tests/_factory.py` (`make_job`, `make_backup_dict`, ...).
- The public API is read-only: no exported name or attribute suggests writing (`tests/test_public_api.py` checks this).

## Conventions

- `.editorconfig`: 4-space indent, LF line endings, UTF-8, final newline.
- Files start with the shebang/encoding/copyright header and `from __future__ import annotations`; docstrings are Google style (`Args:`/`Returns:`/`Raises:`).
- Typing: Python >=3.11, so use `X | None`, builtin generics, `os.PathLike[str]`, `datetime.UTC`, f-strings, and import abstract types from `collections.abc`.
- Tests use stdlib `unittest` style, run via pytest.
- Code is ruff-formatted from the start.

## History and privacy

- Small, single-purpose commits in conventional-commit style; every commit must be green on its own (format check, lint, mypy, pytest). No fix-up commits: fix mistakes in unpushed commits by amending or rebasing.
- `CHANGELOG.md` (Keep a Changelog, shown in the docs through `myst-parser`): add user-visible changes under "Unreleased"; leave out CI, test and dependency changes.
- Stage files by name, never `git add .` or `git add -A`. Never commit `.claude/`.
- `StempelUhrAutoBackup.json` in the repo root is a real, personal backup. It is gitignored, but never read, open, grep or print it, copy its contents into code, tests or docs, or load it with the library. Tests use synthetic data.
