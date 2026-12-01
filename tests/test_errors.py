#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the error hierarchy."""

from __future__ import annotations

import copy
import pickle
import unittest

from stempeluhr import errors

FORMAT_ERRORS = (
    errors.MissingFieldError,
    errors.InvalidValueError,
    errors.UnresolvedReferenceError,
)


class ErrorHierarchyTest(unittest.TestCase):
    """Tests for the relations between the exception classes."""

    def test_backup_error_catches_all(self) -> None:
        """``BackupError`` catches every library error."""
        for cls in (errors.BackupFileError, errors.BackupFormatError, *FORMAT_ERRORS):
            with (
                self.subTest(cls=cls.__name__),
                self.assertRaises(errors.BackupError),
            ):
                raise cls("boom")

    def test_format_errors_are_format_errors(self) -> None:
        """The specific errors derive from ``BackupFormatError``."""
        for cls in FORMAT_ERRORS:
            with self.subTest(cls=cls.__name__):
                self.assertTrue(issubclass(cls, errors.BackupFormatError))

    def test_file_error_is_not_format_error(self) -> None:
        """``BackupFileError`` is not a format error."""
        self.assertFalse(issubclass(errors.BackupFileError, errors.BackupFormatError))


class PathTest(unittest.TestCase):
    """Tests for the path carried by format errors."""

    def test_path_prefixes_message(self) -> None:
        """A path is stored and prefixes the message."""
        err = errors.MissingFieldError("missing field", "jobs[0].name")
        self.assertEqual(err.path, "jobs[0].name")
        self.assertEqual(str(err), "jobs[0].name: missing field")

    def test_empty_path(self) -> None:
        """Without a path the message stands alone."""
        err = errors.InvalidValueError("expected str")
        self.assertEqual(err.path, "")
        self.assertEqual(str(err), "expected str")


class ChainingTest(unittest.TestCase):
    """Tests for exception chaining."""

    def test_raise_from_keeps_cause(self) -> None:
        """``raise ... from`` keeps the original exception as cause."""
        cause = ValueError("original")
        with self.assertRaises(errors.BackupError) as ctx:
            try:
                raise cause
            except ValueError as exc:
                raise errors.InvalidValueError("bad", "a.b") from exc
        self.assertIs(ctx.exception.__cause__, cause)
        self.assertEqual(str(ctx.exception), "a.b: bad")


class CopyTest(unittest.TestCase):
    """Tests for serialising and copying errors."""

    def test_pickle_and_deepcopy_round_trip(self) -> None:
        """Pickling and deep-copying keep type, message and path."""
        classes = (errors.BackupFormatError, *FORMAT_ERRORS)
        for cls in classes:
            original = cls("some message", "jobs[0].name")
            copies = {
                "pickle": pickle.loads(pickle.dumps(original)),
                "deepcopy": copy.deepcopy(original),
            }
            for how, clone in copies.items():
                with self.subTest(cls=cls.__name__, how=how):
                    self.assertIs(type(clone), cls)
                    self.assertEqual(clone.path, "jobs[0].name")
                    self.assertEqual(clone.message, "some message")
                    self.assertEqual(str(clone), "jobs[0].name: some message")


if __name__ == "__main__":
    unittest.main()
