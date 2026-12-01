#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-01
#
"""Tests for the private read-only ``FrozenMapping``."""

from __future__ import annotations

import copy
import pickle
import unittest
from collections.abc import Mapping

from stempeluhr._frozen import FrozenMapping


class FrozenMappingTest(unittest.TestCase):
    """Tests for ``FrozenMapping``."""

    def test_mapping_access(self) -> None:
        """It behaves like a mapping and keeps the insertion order."""
        mapping = FrozenMapping({"b": 1, "a": 2})
        self.assertIsInstance(mapping, Mapping)
        self.assertEqual(mapping["b"], 1)
        self.assertIsNone(mapping.get("missing"))
        self.assertIn("a", mapping)
        self.assertEqual(list(mapping), ["b", "a"])
        self.assertEqual(len(mapping), 2)

    def test_empty_by_default(self) -> None:
        """Without data the mapping is empty."""
        self.assertEqual(dict(FrozenMapping()), {})

    def test_copies_the_given_data(self) -> None:
        """Changing the source later does not change the mapping."""
        source = {"a": 1}
        mapping = FrozenMapping(source)
        source["a"] = 2
        self.assertEqual(mapping["a"], 1)

    def test_is_read_only(self) -> None:
        """Items cannot be set or deleted and no attribute can be added."""
        mapping = FrozenMapping({"a": 1})
        with self.assertRaises(TypeError):
            mapping["a"] = 2  # type: ignore[index]
        with self.assertRaises(TypeError):
            del mapping["a"]  # type: ignore[attr-defined]
        with self.assertRaises(AttributeError):
            mapping.other = 1  # type: ignore[attr-defined]
        for name in ("clear", "pop", "popitem", "setdefault", "update"):
            with self.subTest(method=name):
                self.assertFalse(hasattr(mapping, name))

    def test_equality(self) -> None:
        """It equals any mapping with the same items."""
        mapping = FrozenMapping({"a": 1})
        self.assertEqual(mapping, FrozenMapping({"a": 1}))
        self.assertEqual(mapping, {"a": 1})
        self.assertNotEqual(mapping, {"a": 2})

    def test_is_not_hashable(self) -> None:
        """Hashing raises ``TypeError``."""
        with self.assertRaises(TypeError):
            hash(FrozenMapping())

    def test_repr(self) -> None:
        """The representation names the type and shows the items."""
        self.assertEqual(repr(FrozenMapping({"a": 1})), "FrozenMapping({'a': 1})")

    def test_copy_and_pickle(self) -> None:
        """Every way of copying gives an equal, read-only mapping."""
        original = FrozenMapping({"a": FrozenMapping({"b": (1, 2)})})
        clones = {
            "copy": copy.copy(original),
            "deepcopy": copy.deepcopy(original),
            "pickle": pickle.loads(pickle.dumps(original)),
        }
        for name, clone in clones.items():
            with self.subTest(method=name):
                self.assertIsInstance(clone, FrozenMapping)
                self.assertIsInstance(clone["a"], FrozenMapping)
                self.assertEqual(clone, original)

    def test_deepcopy_copies_nested_values(self) -> None:
        """A deep copy does not share nested mappings."""
        original = FrozenMapping({"a": FrozenMapping()})
        self.assertIsNot(copy.deepcopy(original)["a"], original["a"])


if __name__ == "__main__":
    unittest.main()
