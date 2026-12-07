#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Raw, deeply frozen records of collections whose schema is unknown."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from stempeluhr._parse import child_path, freeze, req_list, require_mapping

#: A record of a collection whose schema is unknown (``tags``, ``dayData``,
#: ``exportDefinitionTemplates``, ``scheduledNotifications``, ``overtimes``).
#: It is a read-only mapping with the keys of the JSON object; nested objects
#: are read-only mappings and nested lists are tuples. The shape may change once
#: typed models replace it.
RawRecord = Mapping[str, Any]


def parse_raw_records(
    data: Mapping[str, Any], key: str, path: str = ""
) -> tuple[RawRecord, ...]:
    """Read a collection of records with unknown schema.

    Args:
        data: The JSON object that holds the collection.
        key: Name of the collection in ``data``.
        path: Path of ``data``, used in error messages.

    Returns:
        The records in file order, each one deeply frozen: objects are
        ``FrozenMapping`` and lists are tuples. A missing key or a JSON null
        gives an empty tuple. The result does not alias ``data``.

    Raises:
        InvalidValueError: If the collection is not a list or an element is not
            an object. The message carries only the path and the type name.
    """
    if data.get(key) is None:
        return ()
    items = req_list(data, key, path)
    list_path = child_path(path, key)
    return tuple(
        freeze(dict(require_mapping(item, f"{list_path}[{index}]")))
        for index, item in enumerate(items)
    )
