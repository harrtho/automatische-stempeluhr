#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Private helpers for validating and converting backup JSON values.

Error messages carry the path and the type name of the offending value, never
the value itself.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Set
from datetime import UTC, datetime, timedelta
from typing import Any

from stempeluhr._frozen import FrozenMapping
from stempeluhr.errors import InvalidValueError, MissingFieldError

_UTC_PATTERN = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})"
    r"(?:\.([0-9]{1,6})[0-9]*)?"
    r"(?:(Z)|([+-])([0-9]{2}):?([0-9]{2}))",
    re.ASCII,
)


def child_path(path: str, key: str) -> str:
    """Build the path of a child key.

    Args:
        path: Path of the parent, may be empty.
        key: Name of the child key.

    Returns:
        ``key`` if ``path`` is empty, else ``"<path>.<key>"``.
    """
    return f"{path}.{key}" if path else key


def _invalid(path: str, expected: str, value: Any) -> InvalidValueError:
    """Build the error for a value of the wrong type.

    Args:
        path: Path of the value.
        expected: Name of the expected kind of value.
        value: The offending value. Only its type name enters the message.

    Returns:
        The error, ready to be raised by the caller.
    """
    return InvalidValueError(f"expected {expected}, got {type(value).__name__}", path)


def require_mapping(data: Any, path: str) -> Mapping[str, Any]:
    """Ensure that a value is a mapping (JSON object).

    Args:
        data: The value to check.
        path: Path of the value, used in error messages.

    Returns:
        ``data`` unchanged.

    Raises:
        InvalidValueError: If ``data`` is not a mapping. The message carries
            only the path and the type name.
    """
    if not isinstance(data, Mapping):
        raise _invalid(path, "object", data)
    return data


def parse_utc(value: Any, path: str) -> datetime:
    """Parse an ISO-8601 timestamp into a timezone-aware UTC datetime.

    Deliberately stricter than ``datetime.fromisoformat``, which accepts more
    forms (e.g. the basic format or date-only strings) than the backup uses.

    Args:
        value: The JSON value, e.g. ``"2026-07-01T21:59:59.000Z"``. A ``Z``
            suffix or a numeric offset is required; fractional seconds are
            optional and digits beyond the sixth are truncated. Offset hours
            must be at most 23 and offset minutes at most 59.
        path: Path of the value, used in error messages.

    Returns:
        The timestamp as a timezone-aware datetime in UTC.

    Raises:
        InvalidValueError: If ``value`` is not a string, has no timezone
            designator or is not a valid timestamp.
    """
    if not isinstance(value, str):
        raise _invalid(path, "str", value)
    match = _UTC_PATTERN.fullmatch(value)
    if match is None:
        raise InvalidValueError("not a valid UTC timestamp", path)
    year, month, day, hour, minute, second = (int(match.group(i)) for i in range(1, 7))
    fraction = match.group(7)
    microsecond = int(fraction.ljust(6, "0")) if fraction else 0
    try:
        result = datetime(
            year, month, day, hour, minute, second, microsecond, tzinfo=UTC
        )
        if match.group(8) is None:
            offset_hours = int(match.group(10))
            offset_minutes = int(match.group(11))
            if offset_hours > 23 or offset_minutes > 59:
                raise InvalidValueError("not a valid UTC timestamp", path)
            offset = timedelta(hours=offset_hours, minutes=offset_minutes)
            if match.group(9) == "-":
                offset = -offset
            result = result - offset
    except (ValueError, OverflowError) as exc:
        raise InvalidValueError("not a valid UTC timestamp", path) from exc
    return result


def _get(obj: Mapping[str, Any], key: str, path: str, required: bool) -> Any:
    """Look up a key, treating a JSON null like a missing key.

    Args:
        obj: The mapping to read from.
        key: Name of the key.
        path: Path of ``obj``, used in error messages.
        required: Whether a missing or null value is an error.

    Returns:
        The value, or ``None`` if it is missing or null and not required.

    Raises:
        MissingFieldError: If ``required`` is true and the value is missing or
            null.
    """
    value = obj.get(key)
    if value is None and required:
        raise MissingFieldError(
            "required field is missing or null", child_path(path, key)
        )
    return value


def req_str(obj: Mapping[str, Any], key: str, path: str) -> str:
    """Return a required string field.

    Raises:
        MissingFieldError: If the key is missing or null.
        InvalidValueError: If the value is not a string.
    """
    value = _get(obj, key, path, True)
    if not isinstance(value, str):
        raise _invalid(child_path(path, key), "str", value)
    return value


def opt_str(obj: Mapping[str, Any], key: str, path: str) -> str | None:
    """Return an optional string field, ``None`` if missing or null."""
    if _get(obj, key, path, False) is None:
        return None
    return req_str(obj, key, path)


def req_bool(obj: Mapping[str, Any], key: str, path: str) -> bool:
    """Return a required boolean field.

    Raises:
        MissingFieldError: If the key is missing or null.
        InvalidValueError: If the value is not a boolean.
    """
    value = _get(obj, key, path, True)
    if not isinstance(value, bool):
        raise _invalid(child_path(path, key), "bool", value)
    return value


def req_int(obj: Mapping[str, Any], key: str, path: str) -> int:
    """Return a required integer field. Booleans are rejected.

    Raises:
        MissingFieldError: If the key is missing or null.
        InvalidValueError: If the value is not an integer.
    """
    value = _get(obj, key, path, True)
    if isinstance(value, bool) or not isinstance(value, int):
        raise _invalid(child_path(path, key), "int", value)
    return value


def opt_int(obj: Mapping[str, Any], key: str, path: str) -> int | None:
    """Return an optional integer field, ``None`` if missing or null."""
    if _get(obj, key, path, False) is None:
        return None
    return req_int(obj, key, path)


def req_number(obj: Mapping[str, Any], key: str, path: str) -> float:
    """Return a required number field as float. Booleans are rejected.

    Raises:
        MissingFieldError: If the key is missing or null.
        InvalidValueError: If the value is neither an int nor a float, or if
            it is not finite (NaN, infinity) or too large for a float.
    """
    value = _get(obj, key, path, True)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise _invalid(child_path(path, key), "number", value)
    try:
        result = float(value)
    except OverflowError as exc:
        raise InvalidValueError("number is too large", child_path(path, key)) from exc
    if not math.isfinite(result):
        raise InvalidValueError("number is not finite", child_path(path, key))
    return result


def opt_number(obj: Mapping[str, Any], key: str, path: str) -> float | None:
    """Return an optional number field as float, ``None`` if missing or null."""
    if _get(obj, key, path, False) is None:
        return None
    return req_number(obj, key, path)


def req_dt(obj: Mapping[str, Any], key: str, path: str) -> datetime:
    """Return a required timestamp field as UTC datetime.

    Raises:
        MissingFieldError: If the key is missing or null.
        InvalidValueError: If the value is not a valid timestamp.
    """
    value = _get(obj, key, path, True)
    return parse_utc(value, child_path(path, key))


def opt_dt(obj: Mapping[str, Any], key: str, path: str) -> datetime | None:
    """Return an optional timestamp field, ``None`` if missing or null."""
    value = _get(obj, key, path, False)
    if value is None:
        return None
    return parse_utc(value, child_path(path, key))


def req_list(obj: Mapping[str, Any], key: str, path: str) -> list[Any]:
    """Return a required list field.

    The raw, mutable list of the parsed JSON is returned; callers must pass it
    through ``freeze`` before storing it on a model.

    Raises:
        MissingFieldError: If the key is missing or null.
        InvalidValueError: If the value is not a list.
    """
    value = _get(obj, key, path, True)
    if not isinstance(value, list):
        raise _invalid(child_path(path, key), "list", value)
    return value


def req_mapping(obj: Mapping[str, Any], key: str, path: str) -> Mapping[str, Any]:
    """Return a required mapping (JSON object) field.

    The raw, mutable dict of the parsed JSON is returned; callers must pass it
    through ``freeze`` before storing it on a model.

    Raises:
        MissingFieldError: If the key is missing or null.
        InvalidValueError: If the value is not an object.
    """
    value = _get(obj, key, path, True)
    if not isinstance(value, dict):
        raise _invalid(child_path(path, key), "object", value)
    return value


def freeze(value: Any) -> Any:
    """Deeply convert a JSON value into an immutable structure.

    Args:
        value: Any JSON value.

    Returns:
        Dicts become ``FrozenMapping`` and lists become tuples, recursively.
        Every other value is returned unchanged.
    """
    if isinstance(value, dict):
        return FrozenMapping({k: freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze(v) for v in value)
    return value


def split_extra(obj: Mapping[str, Any], known: Set[str]) -> Mapping[str, Any]:
    """Collect the keys of ``obj`` that are not in ``known``.

    Args:
        obj: The JSON object.
        known: Keys the caller handles itself.

    Returns:
        An immutable, deeply frozen mapping of the unknown keys.
    """
    return FrozenMapping({k: freeze(v) for k, v in obj.items() if k not in known})
