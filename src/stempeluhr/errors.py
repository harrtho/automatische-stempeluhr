#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Exceptions raised while reading a backup file.

Messages carry the location and the kind of a value, never the value itself.
"""

from __future__ import annotations


class BackupError(Exception):
    """Base class for all errors raised by this library."""


class BackupFileError(BackupError):
    """The input could not be read as JSON.

    Raised if a file cannot be read, if the input is larger than
    ``max_bytes``, if it cannot be decoded (a file has to be UTF-8) or if it is
    not valid JSON.
    """


class BackupFormatError(BackupError):
    """The backup content does not have the expected structure.

    Args:
        message: Description of the problem. Pass a value *kind* (e.g. the
            type name), never the value itself.
        path: Location of the problem inside the backup, e.g. ``jobs[0].name``.
            Empty if unknown.

    Attributes:
        message: Description of the problem, without the path.
        path: Location of the problem, empty if unknown.
    """

    def __init__(self, message: str, path: str = "") -> None:
        """Store the message and the path.

        Args:
            message: Description of the problem.
            path: Location of the problem inside the backup.
        """
        # Both arguments go to Exception so pickle/copy restore the path too.
        super().__init__(message, path)
        self.message = message
        self.path = path

    def __str__(self) -> str:
        """Return the message, prefixed with the path if there is one."""
        if self.path:
            return f"{self.path}: {self.message}"
        return self.message


class MissingFieldError(BackupFormatError):
    """A required field is missing."""


class InvalidValueError(BackupFormatError):
    """A field has a value of the wrong type or an unusable value.

    ``Backup.from_dict``, ``Backup.from_json`` and ``Backup.from_file`` also
    raise it for data that is nested too deeply; ``path`` is then empty.
    ``Preference.decoded`` and the typed accessors of ``Preference`` raise it
    with the path ``value``.
    """


class UnresolvedReferenceError(BackupFormatError):
    """A reference points to an entry that does not exist.

    Only ``Backup.validate`` raises it; loading never checks references.
    """
