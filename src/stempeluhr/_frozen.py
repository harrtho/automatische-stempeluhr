#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-01
#
"""A private read-only mapping that can be copied and pickled.

``types.MappingProxyType`` is read-only too, but it can be neither pickled nor
deep-copied, which also breaks ``dataclasses.asdict`` on every model holding
one.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any


class FrozenMapping(Mapping[str, Any]):
    """A read-only mapping over a private copy of the given data.

    It compares equal to any mapping with the same items and is not hashable.

    Args:
        data: The items of the mapping, copied. ``None`` gives an empty one.
    """

    __slots__ = ("_data",)

    _data: dict[str, Any]

    def __init__(self, data: Mapping[str, Any] | None = None) -> None:
        """Copy the items of ``data``."""
        self._data = {} if data is None else dict(data)

    def __getitem__(self, key: str) -> Any:
        """Return the value of ``key``."""
        return self._data[key]

    def __iter__(self) -> Iterator[str]:
        """Iterate over the keys in insertion order."""
        return iter(self._data)

    def __len__(self) -> int:
        """Return the number of items."""
        return len(self._data)

    def __repr__(self) -> str:
        """Return the type name with the items."""
        return f"{type(self).__name__}({self._data!r})"

    def __reduce__(self) -> tuple[Any, ...]:
        """Rebuild from a plain dict when pickled or copied."""
        return type(self), (self._data,)
