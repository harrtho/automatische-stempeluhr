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
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from stempeluhr._frozen import FrozenMapping
from stempeluhr._parse import opt_str, req_str, require_mapping, split_extra
from stempeluhr.errors import InvalidValueError

_PREFERENCE_KEYS = frozenset({"key", "value", "jobId"})


def _reject_constant(name: str) -> Any:
    """Reject the non-finite JSON constants, like ``req_number`` does."""
    raise ValueError("non-finite number")


@dataclass(frozen=True, slots=True)
class Preference:
    """A preference (entry of ``preferences``).

    Attributes:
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
        default_factory=FrozenMapping,
        compare=False,
        hash=False,
        repr=False,
    )

    @property
    def decoded(self) -> Any:
        """The value decoded from JSON, computed on every access.

        Returns:
            The decoded value, which is a ``str``, ``bool``, ``int``,
            ``float``, ``list``, ``dict`` or ``None`` (JSON ``null``). Every
            access parses ``value`` again, so a list or dict is a new, mutable
            object whose changes do not affect the preference.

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

    def _typed(self, expected: type, name: str) -> Any:
        """Return ``decoded`` if it is exactly of type ``expected``.

        ``bool`` is a subclass of ``int`` in Python, but a JSON boolean is not
        a number, so the type is compared exactly.
        """
        value = self.decoded
        if type(value) is not expected:
            raise InvalidValueError(f"value is not {name}", "value")
        return value

    def as_bool(self) -> bool:
        """Return the value as a bool.

        Returns:
            The decoded value if it is a JSON boolean.

        Raises:
            InvalidValueError: If the value is not valid JSON (see
                ``decoded``) or not a JSON boolean. The message carries no
                content of the value.
        """
        result: bool = self._typed(bool, "a bool")
        return result

    def as_int(self) -> int:
        """Return the value as an int.

        Returns:
            The decoded value if it is a JSON integer. A JSON boolean is not
            accepted, and neither is a number written with a fraction or
            exponent such as ``1.0``.

        Raises:
            InvalidValueError: If the value is not valid JSON (see
                ``decoded``) or not a JSON integer. The message carries no
                content of the value.
        """
        result: int = self._typed(int, "an int")
        return result

    def as_float(self) -> float:
        """Return the value as a float.

        Returns:
            The decoded value if it is a JSON number. A JSON integer is
            accepted and converted, so ``2`` gives ``2.0``. A JSON boolean is
            not accepted. The result is always finite.

        Raises:
            InvalidValueError: If the value is not valid JSON (see
                ``decoded``), not a JSON number, or not representable as a
                finite float (e.g. ``1e400`` or an integer too large for a
                float). The message carries no content of the value.
        """
        value = self.decoded
        try:
            result = (
                float(value) if type(value) is int else self._typed(float, "a number")
            )
        except OverflowError as exc:
            raise InvalidValueError("value is not a finite number", "value") from exc
        if not math.isfinite(result):
            raise InvalidValueError("value is not a finite number", "value")
        return result

    def as_str(self) -> str:
        """Return the value as a str.

        Returns:
            The decoded value if it is a JSON string.

        Raises:
            InvalidValueError: If the value is not valid JSON (see
                ``decoded``) or not a JSON string. The message carries no
                content of the value.
        """
        result: str = self._typed(str, "a str")
        return result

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
