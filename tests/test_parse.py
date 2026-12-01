#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the private parse helpers."""

from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from stempeluhr import _parse as p
from stempeluhr.errors import InvalidValueError, MissingFieldError


class ParseUtcTest(unittest.TestCase):
    """Tests for ``parse_utc``."""

    def test_z_with_millis(self):
        """A ``Z`` timestamp with milliseconds is parsed as UTC."""
        result = p.parse_utc("2026-07-01T21:59:59.000Z", "x")
        self.assertEqual(result, datetime(2026, 7, 1, 21, 59, 59, tzinfo=UTC))
        self.assertEqual(result.utcoffset(), timedelta(0))

    def test_z_with_fraction(self):
        """The fraction is converted to microseconds."""
        result = p.parse_utc("2026-07-01T21:59:59.123Z", "x")
        self.assertEqual(result.microsecond, 123000)

    def test_z_without_fraction(self):
        """The fraction is optional."""
        result = p.parse_utc("2026-07-01T21:59:59Z", "x")
        self.assertEqual(result, datetime(2026, 7, 1, 21, 59, 59, tzinfo=UTC))

    def test_utc_offset(self):
        """A zero offset is accepted."""
        result = p.parse_utc("2026-07-01T21:59:59.000+00:00", "x")
        self.assertEqual(result, datetime(2026, 7, 1, 21, 59, 59, tzinfo=UTC))

    def test_other_offset_converted(self):
        """Non-zero offsets are converted to UTC."""
        result = p.parse_utc("2026-07-02T00:30:00+02:00", "x")
        self.assertEqual(result, datetime(2026, 7, 1, 22, 30, tzinfo=UTC))
        self.assertEqual(result.utcoffset(), timedelta(0))
        result = p.parse_utc("2026-07-01T20:00:00-03:30", "x")
        self.assertEqual(result, datetime(2026, 7, 1, 23, 30, tzinfo=UTC))

    def test_naive_rejected(self):
        """Timestamps without a timezone are rejected."""
        for value in ("2026-07-01T21:59:59", "2026-07-01T21:59:59.000"):
            with self.subTest(value=value):
                with self.assertRaises(InvalidValueError) as ctx:
                    p.parse_utc(value, "a.b")
                self.assertEqual(ctx.exception.path, "a.b")

    def test_garbage_rejected(self):
        """Malformed, impossible and date-only values are rejected."""
        for value in ("", "yesterday", "2026-13-01T00:00:00Z", "2026-07-01"):
            with (
                self.subTest(value=value),
                self.assertRaises(InvalidValueError),
            ):
                p.parse_utc(value, "a")

    def test_non_string_rejected(self):
        """A non-string raises with its type name."""
        for value in (None, 5, 1.5, True, []):
            with self.subTest(value=value):
                with self.assertRaises(InvalidValueError) as ctx:
                    p.parse_utc(value, "a")
                self.assertIn(type(value).__name__, str(ctx.exception))

    def test_trailing_newline_rejected(self):
        """A trailing newline is rejected."""
        for value in ("2026-07-01T21:59:59Z\n", "2026-07-01T21:59:59+02:00\n"):
            with (
                self.subTest(value=value),
                self.assertRaises(InvalidValueError),
            ):
                p.parse_utc(value, "a")

    def test_non_ascii_digits_rejected(self):
        """Digits outside ASCII are rejected."""
        with self.assertRaises(InvalidValueError):
            p.parse_utc("\u0662026-07-01T21:59:59Z", "a")
        with self.assertRaises(InvalidValueError):
            p.parse_utc("2026-07-01T21:59:59.\u0661Z", "a")

    def test_offset_out_of_range_rejected(self):
        """Offsets beyond 23 hours or 59 minutes are rejected."""
        for value in (
            "2026-07-01T12:00:00+99:99",
            "2026-07-01T12:00:00+24:00",
            "2026-07-01T12:00:00-00:60",
        ):
            with (
                self.subTest(value=value),
                self.assertRaises(InvalidValueError),
            ):
                p.parse_utc(value, "a")

    def test_max_offset_accepted(self):
        """The largest allowed offset is accepted."""
        result = p.parse_utc("2026-07-01T12:00:00+23:59", "a")
        self.assertEqual(result, datetime(2026, 6, 30, 12, 1, tzinfo=UTC))

    def test_fraction_longer_than_six_digits_is_truncated(self):
        """Digits after the sixth are dropped, not rounded."""
        result = p.parse_utc("2026-07-01T21:59:59.1234569Z", "x")
        self.assertEqual(result.microsecond, 123456)

    def test_offset_without_colon(self):
        """An offset without a colon is accepted."""
        result = p.parse_utc("2026-07-02T00:30:00+0200", "x")
        self.assertEqual(result, datetime(2026, 7, 1, 22, 30, tzinfo=UTC))

    def test_lowercase_designators_rejected(self):
        """Lowercase ``t`` and ``z`` are rejected."""
        for value in ("2026-07-01t21:59:59Z", "2026-07-01T21:59:59z"):
            with (
                self.subTest(value=value),
                self.assertRaises(InvalidValueError),
            ):
                p.parse_utc(value, "a")

    def test_out_of_range_after_offset_rejected(self):
        """A result outside the ``datetime`` range is rejected."""
        for value in ("0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"):
            with self.subTest(value=value):
                with self.assertRaises(InvalidValueError) as ctx:
                    p.parse_utc(value, "a")
                self.assertEqual(ctx.exception.path, "a")

    def test_message_does_not_leak_value(self):
        """The error message does not contain the value."""
        with self.assertRaises(InvalidValueError) as ctx:
            p.parse_utc("secret-text", "a")
        self.assertNotIn("secret-text", str(ctx.exception))


class ChildPathTest(unittest.TestCase):
    """Tests for ``child_path``."""

    def test_child_path(self):
        """A dot joins parent and key unless the parent is empty."""
        self.assertEqual(p.child_path("", "name"), "name")
        self.assertEqual(p.child_path("timers[3]", "startDate"), "timers[3].startDate")


class RequireMappingTest(unittest.TestCase):
    """Tests for ``require_mapping``."""

    def test_returns_mapping(self):
        """A mapping is returned unchanged."""
        data = {"a": 1}
        self.assertIs(p.require_mapping(data, "jobs[0]"), data)

    def test_rejects_non_mapping(self):
        """Other values raise with the type name but not the value."""
        for value in (None, [], "secret-text", 3, True):
            with self.subTest(value=value):
                with self.assertRaises(InvalidValueError) as ctx:
                    p.require_mapping(value, "jobs[4]")
                self.assertEqual(ctx.exception.path, "jobs[4]")
                self.assertIn(type(value).__name__, str(ctx.exception))
                self.assertNotIn("secret-text", str(ctx.exception))


class RequiredOptionalTest(unittest.TestCase):
    """Tests for the ``req_*`` and ``opt_*`` field helpers."""

    def test_valid_values(self):
        """Each helper returns a valid value."""
        obj = {"s": "a", "b": True, "i": 3, "f": 1.5, "dt": "2026-07-01T00:00:00.000Z"}
        self.assertEqual(p.req_str(obj, "s", ""), "a")
        self.assertIs(p.req_bool(obj, "b", ""), True)
        self.assertEqual(p.req_int(obj, "i", ""), 3)
        self.assertEqual(p.req_number(obj, "f", ""), 1.5)
        self.assertEqual(p.req_dt(obj, "dt", "").year, 2026)
        self.assertEqual(p.opt_str(obj, "s", ""), "a")
        self.assertEqual(p.opt_int(obj, "i", ""), 3)
        self.assertEqual(p.opt_number(obj, "f", ""), 1.5)
        self.assertEqual(p.opt_dt(obj, "dt", "").year, 2026)

    def test_number_returns_float(self):
        """The number helpers convert integers to ``float``."""
        for helper in (p.req_number, p.opt_number):
            result = helper({"n": 2}, "n", "")
            self.assertIsInstance(result, float)
            self.assertEqual(result, 2.0)

    def test_required_missing_or_null(self):
        """Required helpers raise on a missing or null key."""
        helpers = (
            p.req_str,
            p.req_bool,
            p.req_int,
            p.req_number,
            p.req_dt,
            p.req_list,
            p.req_mapping,
        )
        for helper in helpers:
            for obj in ({}, {"k": None}):
                with self.subTest(helper=helper.__name__, obj=obj):
                    with self.assertRaises(MissingFieldError) as ctx:
                        helper(obj, "k", "timers[3]")
                    self.assertEqual(ctx.exception.path, "timers[3].k")

    def test_optional_missing_or_null(self):
        """Optional helpers return ``None`` for a missing or null key."""
        helpers = (p.opt_str, p.opt_int, p.opt_number, p.opt_dt)
        for helper in helpers:
            for obj in ({}, {"k": None}):
                with self.subTest(helper=helper.__name__, obj=obj):
                    self.assertIsNone(helper(obj, "k", ""))

    def test_wrong_type(self):
        """A wrong type raises with the path and type name."""
        cases = (
            (p.req_str, 1),
            (p.opt_str, 1),
            (p.req_bool, 1),
            (p.req_bool, "x"),
            (p.req_int, "1"),
            (p.req_int, 1.5),
            (p.opt_int, "1"),
            (p.req_number, "1"),
            (p.opt_number, []),
            (p.req_dt, 5),
            (p.opt_dt, 5),
            (p.req_list, {}),
            (p.req_list, "ab"),
            (p.req_mapping, []),
            (p.req_mapping, "ab"),
        )
        for helper, value in cases:
            with self.subTest(helper=helper.__name__, value=value):
                with self.assertRaises(InvalidValueError) as ctx:
                    helper({"k": value}, "k", "a")
                self.assertEqual(ctx.exception.path, "a.k")
                self.assertIn(type(value).__name__, str(ctx.exception))

    def test_non_finite_number_rejected(self):
        """NaN and infinities are rejected."""
        for helper in (p.req_number, p.opt_number):
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(helper=helper.__name__, value=value):
                    with self.assertRaises(InvalidValueError) as ctx:
                        helper({"k": value}, "k", "a")
                    self.assertEqual(ctx.exception.path, "a.k")

    def test_huge_int_number_rejected(self):
        """An integer too large for ``float`` is rejected."""
        for helper in (p.req_number, p.opt_number):
            with self.subTest(helper=helper.__name__):
                with self.assertRaises(InvalidValueError) as ctx:
                    helper({"k": 10**400}, "k", "a")
                self.assertEqual(ctx.exception.path, "a.k")
                self.assertIsInstance(ctx.exception.__cause__, OverflowError)

    def test_bool_rejected_for_int_and_number(self):
        """Booleans do not count as numbers."""
        for helper in (p.req_int, p.opt_int, p.req_number, p.opt_number):
            for value in (True, False):
                with (
                    self.subTest(helper=helper.__name__, value=value),
                    self.assertRaises(InvalidValueError),
                ):
                    helper({"k": value}, "k", "")

    def test_empty_path_uses_bare_key(self):
        """With an empty parent path the error path is the key."""
        with self.assertRaises(InvalidValueError) as ctx:
            p.req_str({"k": 1}, "k", "")
        self.assertEqual(ctx.exception.path, "k")

    def test_message_does_not_leak_value(self):
        """The message names the type but not the value."""
        with self.assertRaises(InvalidValueError) as ctx:
            p.req_int({"k": "secret-text"}, "k", "")
        self.assertNotIn("secret-text", str(ctx.exception))
        self.assertIn("str", str(ctx.exception))

    def test_dt_error_path(self):
        """A bad timestamp reports the full path of its key."""
        with self.assertRaises(InvalidValueError) as ctx:
            p.req_dt({"startDate": "nope"}, "startDate", "timers[3]")
        self.assertEqual(ctx.exception.path, "timers[3].startDate")

    def test_list_and_mapping_returned(self):
        """Lists and mappings are returned as given."""
        self.assertEqual(p.req_list({"k": [1, 2]}, "k", ""), [1, 2])
        self.assertEqual(p.req_mapping({"k": {"a": 1}}, "k", ""), {"a": 1})


class FreezeTest(unittest.TestCase):
    """Tests for ``freeze``."""

    def test_dict_is_read_only(self):
        """A frozen dict cannot be modified."""
        frozen = p.freeze({"a": 1})
        self.assertEqual(frozen["a"], 1)
        with self.assertRaises(TypeError):
            frozen["a"] = 2

    def test_nested_lists_become_tuples(self):
        """Nested lists and dicts are frozen recursively."""
        frozen = p.freeze({"a": [1, [2, {"b": [3]}]]})
        self.assertEqual(frozen["a"][0], 1)
        self.assertIsInstance(frozen["a"], tuple)
        self.assertIsInstance(frozen["a"][1], tuple)
        inner = frozen["a"][1][1]
        with self.assertRaises(TypeError):
            inner["b"] = 1
        self.assertEqual(inner["b"], (3,))

    def test_list_to_tuple(self):
        """A list becomes a tuple."""
        self.assertEqual(p.freeze([1, 2]), (1, 2))

    def test_scalars_unchanged(self):
        """Scalars are returned unchanged."""
        for value in (None, 1, 1.5, "a", True):
            self.assertIs(p.freeze(value), value)

    def test_source_not_aliased(self):
        """Changing the source does not change the frozen result."""
        source = {"a": [1]}
        frozen = p.freeze(source)
        source["a"].append(2)
        self.assertEqual(frozen["a"], (1,))


class SplitExtraTest(unittest.TestCase):
    """Tests for ``split_extra``."""

    def test_unknown_keys(self):
        """Only unknown keys are returned, frozen."""
        extra = p.split_extra({"a": 1, "b": [1], "c": {"d": 2}}, {"a"})
        self.assertEqual(set(extra), {"b", "c"})
        self.assertEqual(extra["b"], (1,))

    def test_immutable(self):
        """The result and its nested mappings are read-only."""
        extra = p.split_extra({"a": 1, "c": {"d": 2}}, {"a"})
        with self.assertRaises(TypeError):
            extra["x"] = 1
        with self.assertRaises(TypeError):
            extra["c"]["d"] = 3

    def test_all_known_is_empty(self):
        """With only known keys the result is empty."""
        self.assertEqual(len(p.split_extra({"a": 1}, {"a"})), 0)


if __name__ == "__main__":
    unittest.main()
