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

    def test_as_accessors_return_typed_values(self):
        """Each accessor returns a value of the matching JSON type."""
        cases = (
            ("as_bool", "true", True),
            ("as_bool", "false", False),
            ("as_int", "42", 42),
            ("as_int", "-7", -7),
            ("as_float", "1.5", 1.5),
            ("as_float", "1e2", 100.0),
            ("as_str", '"text"', "text"),
            ("as_str", '""', ""),
        )
        for method, raw, expected in cases:
            with self.subTest(method=method, raw=raw):
                result = getattr(
                    Preference.from_dict(make_preference(value=raw)), method
                )()
                self.assertEqual(result, expected)
                self.assertIs(type(result), type(expected))

    def test_as_float_accepts_int(self):
        """A JSON integer is converted by ``as_float``."""
        result = Preference.from_dict(make_preference(value="2")).as_float()
        self.assertEqual(result, 2.0)
        self.assertIsInstance(result, float)

    def test_as_float_rejects_non_finite_results(self):
        """Overflowing numbers do not give ``inf`` or a bare OverflowError."""
        for raw in ("1" + "0" * 400, "-" + "1" + "0" * 400, "1e400", "-1e400"):
            with self.subTest(raw=raw[:8]):
                preference = Preference.from_dict(make_preference(value=raw))
                with self.assertRaises(InvalidValueError) as ctx:
                    preference.as_float()
                self.assertEqual(ctx.exception.path, "value")
                self.assertEqual(ctx.exception.message, "value is not a finite number")

    def test_as_int_accepts_huge_integer(self):
        """A huge JSON integer is still a valid int."""
        raw = "1" + "0" * 400
        self.assertEqual(
            Preference.from_dict(make_preference(value=raw)).as_int(), 10**400
        )

    def test_as_int_rejects_float_notation(self):
        """A number written as a float is not an int."""
        for raw in ("1.0", "1e2"):
            with self.subTest(raw=raw), self.assertRaises(InvalidValueError):
                Preference.from_dict(make_preference(value=raw)).as_int()

    def test_bool_is_not_a_number(self):
        """A JSON boolean is rejected by the numeric accessors."""
        for raw in ("true", "false"):
            preference = Preference.from_dict(make_preference(value=raw))
            with self.subTest(raw=raw):
                with self.assertRaises(InvalidValueError):
                    preference.as_int()
                with self.assertRaises(InvalidValueError):
                    preference.as_float()

    def test_as_accessors_reject_other_types(self):
        """Every accessor rejects values of the other JSON types."""
        raws = {
            "as_bool": ("1", "0", '"true"', "null", "[]", "{}"),
            "as_int": ('"1"', "null", "[]", "{}"),
            "as_float": ('"1.5"', "null", "[]", "{}"),
            "as_str": ("1", "1.5", "true", "null", "[]", "{}"),
        }
        for method, values in raws.items():
            for raw in values:
                with self.subTest(method=method, raw=raw):
                    preference = Preference.from_dict(make_preference(value=raw))
                    with self.assertRaises(InvalidValueError) as ctx:
                        getattr(preference, method)()
                    self.assertEqual(ctx.exception.path, "value")

    def test_as_accessor_errors_carry_no_content(self):
        """A type mismatch does not leak the value."""
        preference = Preference.from_dict(make_preference(value='"secret-text"'))
        for method in ("as_bool", "as_int", "as_float"):
            with self.subTest(method=method):
                with self.assertRaises(InvalidValueError) as ctx:
                    getattr(preference, method)()
                self.assertNotIn("secret", str(ctx.exception))
        number = Preference.from_dict(make_preference(value="12345"))
        with self.assertRaises(InvalidValueError) as ctx:
            number.as_str()
        self.assertNotIn("12345", str(ctx.exception))

    def test_as_accessors_propagate_decode_errors(self):
        """Invalid JSON and non-finite numbers raise ``InvalidValueError``."""
        for raw in ("{not-json", "", "NaN", "Infinity", "-Infinity"):
            preference = Preference.from_dict(make_preference(value=raw))
            for method in ("as_bool", "as_int", "as_float", "as_str"):
                with self.subTest(raw=raw, method=method):
                    with self.assertRaises(InvalidValueError) as ctx:
                        getattr(preference, method)()
                    self.assertEqual(ctx.exception.path, "value")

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
