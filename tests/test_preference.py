#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the Preference model."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError

from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.preference import Preference
from tests._factory import JOB_ID, make_preference


class PreferenceTest(unittest.TestCase):
    """Tests for ``Preference.from_dict`` and the resulting model."""

    def test_happy_path(self):
        """Every key is mapped to its model attribute."""
        preference = Preference.from_dict(
            make_preference(key="key.a", value='"text"', jobId=JOB_ID)
        )
        self.assertEqual(preference.key, "key.a")
        self.assertEqual(preference.value, '"text"')
        self.assertEqual(preference.job_id, JOB_ID)
        self.assertEqual(len(preference.extra), 0)

    def test_value_not_decoded_on_load(self):
        """``value`` stays the raw string."""
        preference = Preference.from_dict(make_preference(value="true"))
        self.assertEqual(preference.value, "true")
        self.assertIsInstance(preference.value, str)

    def test_decoded_values(self):
        """``decoded`` parses the JSON value, also on repeated access."""
        cases = (
            ('"text"', "text"),
            ("true", True),
            ("false", False),
            ("42", 42),
            ("1.5", 1.5),
            ('{"a": [1, 2]}', {"a": [1, 2]}),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                preference = Preference.from_dict(make_preference(value=raw))
                self.assertEqual(preference.decoded, expected)
                self.assertEqual(preference.decoded, expected)

    def test_decoded_bool_is_bool(self):
        """A JSON boolean decodes to ``bool``."""
        self.assertIs(Preference.from_dict(make_preference(value="true")).decoded, True)

    def test_malformed_value_loads_but_fails_on_access(self):
        """Bad JSON fails only on ``decoded``, without leaking it."""
        preference = Preference.from_dict(make_preference(value="{secret-not-json"))
        self.assertEqual(preference.value, "{secret-not-json")
        with self.assertRaises(InvalidValueError) as ctx:
            _ = preference.decoded
        self.assertIsInstance(ctx.exception.__cause__, ValueError)
        self.assertNotIn("secret", str(ctx.exception))

    def test_deeply_nested_value_fails_on_access(self):
        """A deeply nested value raises ``InvalidValueError``."""
        preference = Preference.from_dict(make_preference(value="[" * 100000))
        with self.assertRaises(InvalidValueError) as ctx:
            _ = preference.decoded
        self.assertIsInstance(ctx.exception.__cause__, (ValueError, RecursionError))
        self.assertEqual(ctx.exception.path, "value")

    def test_non_finite_constants_rejected_on_access(self):
        """``NaN`` and infinities are rejected when decoding."""
        for raw in ("NaN", "Infinity", "-Infinity", '{"a": [NaN]}'):
            with self.subTest(raw=raw):
                preference = Preference.from_dict(make_preference(value=raw))
                with self.assertRaises(InvalidValueError) as ctx:
                    _ = preference.decoded
                self.assertIsInstance(ctx.exception.__cause__, ValueError)

    def test_empty_value_fails_on_access(self):
        """An empty value cannot be decoded."""
        preference = Preference.from_dict(make_preference(value=""))
        with self.assertRaises(InvalidValueError):
            _ = preference.decoded

    def test_null_and_missing_job_id(self):
        """A null or missing ``jobId`` becomes ``None``."""
        self.assertIsNone(Preference.from_dict(make_preference(jobId=None)).job_id)
        data = make_preference()
        del data["jobId"]
        self.assertIsNone(Preference.from_dict(data).job_id)

    def test_missing_required_keys_path(self):
        """A missing required key raises with the path of that key."""
        for key in ("key", "value"):
            with self.subTest(key=key):
                data = make_preference()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    Preference.from_dict(data, "preferences[1]")
                self.assertEqual(ctx.exception.path, "preferences[1]." + key)

    def test_non_str_value_rejected(self):
        """A non-string value is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Preference.from_dict(make_preference(value=True), "preferences[1]")
        self.assertEqual(ctx.exception.path, "preferences[1].value")

    def test_not_an_object(self):
        """A non-object entry is rejected."""
        with self.assertRaises(InvalidValueError):
            Preference.from_dict([], "preferences[0]")  # type: ignore[arg-type]

    def test_extra(self):
        """Unknown keys are kept frozen in ``extra`` and not shown."""
        preference = Preference.from_dict(make_preference(futureKey=[1]))
        self.assertEqual(preference.extra["futureKey"], (1,))
        self.assertNotIn("futureKey", repr(preference))

    def test_frozen(self):
        """Attributes cannot be reassigned."""
        preference = Preference.from_dict(make_preference())
        with self.assertRaises(FrozenInstanceError):
            preference.value = "x"  # type: ignore[misc]

    def test_equality_and_hash_ignore_extra(self):
        """``extra`` affects neither equality nor hash."""
        preference = Preference.from_dict(make_preference())
        same = Preference.from_dict(make_preference(futureKey=1))
        self.assertEqual(preference, same)
        self.assertEqual(hash(preference), hash(same))
        self.assertEqual(len({preference, same}), 1)
        self.assertNotEqual(
            preference, Preference.from_dict(make_preference(value="1"))
        )


if __name__ == "__main__":
    unittest.main()
