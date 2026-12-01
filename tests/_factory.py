#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Builders for synthetic backup data used by the tests.

Only placeholder values are used here. Never copy data from a real backup.
"""

from __future__ import annotations

from typing import Any


def make_migration(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``migrations`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "name": "Migration A",
        "date": "2026-01-01T00:00:00.000Z",
    }
    data.update(overrides)
    return data


def make_backup_info(**overrides: Any) -> dict[str, Any]:
    """Build the synthetic top-level scalars of a backup.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict with the metadata keys of the backup file.
    """
    data: dict[str, Any] = {
        "os": "OS A",
        "device": "Device A",
        "bundleVersion": "1",
        "version": "1",
        "marketingVersion": "1.0",
    }
    data.update(overrides)
    return data
