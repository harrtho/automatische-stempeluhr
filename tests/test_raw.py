#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the raw record collections."""

from __future__ import annotations

import unittest

from stempeluhr._frozen import FrozenMapping
from stempeluhr.errors import InvalidValueError
from stempeluhr.models.raw import parse_raw_records


class ParseRawRecordsTest(unittest.TestCase):
    """Tests for ``parse_raw_records``."""

    def test_empty_list(self):
        """An empty list gives an empty tuple."""
        self.assertEqual(parse_raw_records({"tags": []}, "tags"), ())

    def test_missing_key(self):
        """A missing key gives an empty tuple."""
        self.assertEqual(parse_raw_records({}, "tags"), ())

    def test_null(self):
        """A null collection gives an empty tuple."""
        self.assertEqual(parse_raw_records({"tags": None}, "tags"), ())

    def test_arbitrary_content(self):
        """Records may have any shape."""
        data = {
            "tags": [
                {"a": 1, "b": "x", "c": None, "d": [1, {"e": [2, 3]}], "f": {"g": {}}},
                {},
            ]
        }
        records = parse_raw_records(data, "tags")
        self.assertIsInstance(records, tuple)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["a"], 1)
        self.assertIsNone(records[0]["c"])
        self.assertEqual(records[0]["d"][1]["e"], (2, 3))
        self.assertEqual(records[0]["f"]["g"], {})
        self.assertEqual(len(records[1]), 0)

    def test_immutable(self):
        """Records are frozen recursively."""
        records = parse_raw_records(
            {"tags": [{"a": 1, "nested": {"b": 2}, "items": [1, {"c": 3}]}]}, "tags"
        )
        record = records[0]
        self.assertIsInstance(record, FrozenMapping)
        with self.assertRaises(TypeError):
            record["a"] = 2  # type: ignore[index]
        with self.assertRaises(TypeError):
            record["nested"]["b"] = 3
        self.assertIsInstance(record["nested"], FrozenMapping)
        self.assertIsInstance(record["items"], tuple)
        self.assertIsInstance(record["items"][1], FrozenMapping)

    def test_order_kept(self):
        """Records keep their file order."""
        data = {"tags": [{"n": 3}, {"n": 1}, {"n": 2}]}
        records = parse_raw_records(data, "tags")
        self.assertEqual([r["n"] for r in records], [3, 1, 2])

    def test_non_list_rejected(self):
        """A collection that is not a list is rejected."""
        for value in ({}, "x", 1, True):
            with self.subTest(value=value):
                with self.assertRaises(InvalidValueError) as ctx:
                    parse_raw_records({"dayData": value}, "dayData")
                self.assertEqual(ctx.exception.path, "dayData")
                self.assertIn(type(value).__name__, str(ctx.exception))

    def test_non_list_rejected_with_parent_path(self):
        """The parent path prefixes the path of a bad collection."""
        with self.assertRaises(InvalidValueError) as ctx:
            parse_raw_records({"tags": 1}, "tags", "root")
        self.assertEqual(ctx.exception.path, "root.tags")

    def test_non_dict_element_rejected(self):
        """A non-object element raises with its index, not its value."""
        for element in (1, "secret", [], None, True):
            with self.subTest(element=element):
                with self.assertRaises(InvalidValueError) as ctx:
                    parse_raw_records({"tags": [{}, {}, element]}, "tags")
                self.assertEqual(ctx.exception.path, "tags[2]")
                self.assertNotIn("secret", str(ctx.exception))
                self.assertIn(type(element).__name__, str(ctx.exception))

    def test_non_dict_element_path_with_parent(self):
        """The parent path prefixes the path of a bad element."""
        with self.assertRaises(InvalidValueError) as ctx:
            parse_raw_records({"tags": [1]}, "tags", "root")
        self.assertEqual(ctx.exception.path, "root.tags[0]")

    def test_input_not_aliased(self):
        """Changing the input afterwards does not change the records."""
        data = {"tags": [{"a": [1, 2], "b": {"c": 1}}]}
        records = parse_raw_records(data, "tags")
        data["tags"][0]["a"].append(3)
        data["tags"][0]["b"]["c"] = 2
        data["tags"][0]["new"] = 1
        data["tags"].append({})
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["a"], (1, 2))
        self.assertEqual(records[0]["b"]["c"], 1)
        self.assertNotIn("new", records[0])


if __name__ == "__main__":
    unittest.main()
