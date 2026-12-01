#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``Preference`` model."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from stempeluhr._parse import opt_str, req_str, require_mapping, split_extra
from stempeluhr.errors import InvalidValueError

_PREFERENCE_KEYS = frozenset({"key", "value", "jobId"})


def _reject_constant(name: str) -> Any:
    """Reject the non-finite JSON constants, like ``req_number`` does."""
    raise ValueError("non-finite number")


@dataclass(frozen=True, slots=True)
class Preference:
    """A preference (entry of ``preferences``).

    Args:
        key: Name of the preference.
        value: The raw JSON-encoded string. It is never decoded on load; use
            ``decoded`` for that.
        job_id: Identifier of the job, ``None`` for a global preference.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    key: str
    value: str
    job_id: str | None
    extra: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({}),
        compare=False,
        hash=False,
        repr=False,
    )

    @property
    def decoded(self) -> Any:
        """The value decoded from JSON, computed on every access.

        Returns:
            The decoded value, e.g. a string, bool, number or dict.

        Raises:
            InvalidValueError: If ``value`` is not valid JSON, contains a
                non-finite constant (``NaN``, ``Infinity``, ``-Infinity``) or
                is nested too deeply. The message carries no content of the
                value.
        """
        try:
            return json.loads(self.value, parse_constant=_reject_constant)
        except (ValueError, RecursionError) as exc:
            raise InvalidValueError("value is not valid JSON", "value") from exc

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any], path: str = "preferences[?]"
    ) -> Preference:
        """Build a preference from its JSON entry.

        Args:
            data: The JSON object of one ``preferences`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed preference. The value is kept as the raw string.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type.
        """
        require_mapping(data, path)
        return cls(
            key=req_str(data, "key", path),
            value=req_str(data, "value", path),
            job_id=opt_str(data, "jobId", path),
            extra=split_extra(data, _PREFERENCE_KEYS),
        )
