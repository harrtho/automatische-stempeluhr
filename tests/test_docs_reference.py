#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Tests that the API reference covers the public API."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import stempeluhr

REFERENCE = Path(__file__).resolve().parents[1] / "docs" / "reference"

# A directive that documents a name of the package itself, not a member of it
DIRECTIVE = re.compile(
    r"^\.\. (?:autoclass|autoexception|autofunction|py:type):: stempeluhr\.(\w+)$",
    re.MULTILINE,
)


def documented_names() -> list[str]:
    """Collect the names documented by the reference pages.

    Returns:
        The names, one for every directive found.
    """
    return [
        name
        for page in sorted(REFERENCE.glob("*.rst"))
        for name in DIRECTIVE.findall(page.read_text(encoding="utf-8"))
    ]


class DocsReferenceTest(unittest.TestCase):
    """Compare the reference pages with ``stempeluhr.__all__``."""

    def test_every_public_name_is_documented_exactly_once(self) -> None:
        """The directives name what ``__all__`` lists, nothing more or less."""
        self.assertEqual(sorted(documented_names()), sorted(stempeluhr.__all__))


if __name__ == "__main__":
    unittest.main()
