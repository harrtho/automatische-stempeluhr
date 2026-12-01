# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`automatische-stempeluhr` is a pure-Python library (no runtime dependencies, Python >=3.11) for reading the JSON backup file of the iOS app "Automatische StempelUhr". It is strictly read-only: it parses a backup into immutable models and offers no writing, exporting or evaluation (durations, overtime, target hours); consumers do that.

The library is rebuilt step by step; this file describes the current layout plus the design intent for what follows.

## Commands

Tooling is managed with `uv` (setuptools + setuptools-scm; the version comes from git tags and is written to `src/stempeluhr/_version.py`, which is gitignored).

- Install/sync: `uv sync` (run this first: it generates `_version.py`, which mypy needs)
- Tests: `uv run pytest` (a single module: `uv run pytest tests/test_smoke.py`)
- Format: `uv run ruff format .` (check only: `uv run ruff format --check .`)
- Lint: `uv run ruff check .`
- Types: `uv run mypy` (strict, checks `src/stempeluhr` only)
- Build distribution: `uv build`

## Architecture

- Package `src/stempeluhr/` (src layout) with a `py.typed` marker; tests live in `tests/`. `__init__.py` exposes `__version__`, imported from the generated `_version.py` with a fallback.
- Design intent: frozen slots dataclasses (`@dataclass(frozen=True, slots=True)`), tuples for collections, errors in the `BackupError` family whose messages carry a path and the value kind, never real values.

## Conventions

- `.editorconfig`: 4-space indent, LF line endings, UTF-8, final newline.
- Files start with the shebang/encoding/copyright header and `from __future__ import annotations`; docstrings are Google style (`Args:`/`Returns:`/`Raises:`).
- Typing: Python >=3.11, so use `X | None`, builtin generics, `os.PathLike[str]`, `datetime.UTC`, f-strings, and import abstract types from `collections.abc`.
- Tests use stdlib `unittest` style, run via pytest.
- Code is ruff-formatted from the start.

## History and privacy

- Small, single-purpose commits in conventional-commit style; every commit must be green on its own (format check, lint, mypy, pytest). No fix-up commits: fix mistakes in unpushed commits by amending or rebasing.
- Stage files by name, never `git add .` or `git add -A`. Never commit `.claude/`.
- `StempelUhrAutoBackup.json` in the repo root is a real, personal backup. It is gitignored, but never read, open, grep or print it, copy its contents into code, tests or docs, or load it with the library. Tests use synthetic data.
