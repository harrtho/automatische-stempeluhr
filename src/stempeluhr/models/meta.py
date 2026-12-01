#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Models for the metadata of the backup file."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from stempeluhr._parse import req_str, require_mapping


@dataclass(frozen=True, slots=True)
class BackupInfo:
    """Scalar metadata at the top level of the backup file.

    ``version`` and ``bundle_version`` are kept as opaque strings. This model
    has no ``extra`` field: unknown top-level keys and the top-level
    collections are owned by the ``Backup`` entry point.

    Args:
        os: Operating system of the exporting device.
        device: Model of the exporting device.
        bundle_version: Bundle version of the app.
        version: Backup format version, opaque.
        marketing_version: Marketing version of the app.
    """

    os: str
    device: str
    bundle_version: str
    version: str
    marketing_version: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], path: str = "") -> BackupInfo:
        """Read the scalar metadata from the whole backup object.

        Args:
            data: The top-level JSON object of the backup.
            path: Path of the object, empty for the top level.

        Returns:
            The parsed metadata.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value is not
                a string.
        """
        require_mapping(data, path)
        return cls(
            os=req_str(data, "os", path),
            device=req_str(data, "device", path),
            bundle_version=req_str(data, "bundleVersion", path),
            version=req_str(data, "version", path),
            marketing_version=req_str(data, "marketingVersion", path),
        )
