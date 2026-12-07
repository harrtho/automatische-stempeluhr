Concepts
========

A backup is one JSON file. The library parses it into a
:class:`~stempeluhr.Backup` and does nothing else: it never writes, and it does
not calculate durations, overtime or target hours.

Terms
-----

This is what the entries hold, as far as the data shows. What the app does with
them is not described here, because the library does not know it.

Job
   Has a name. Timers, absences, absence types, locations, contingents and work
   plans each belong to one job; preferences may.

Timer and pause
   A start and, unless it is still running, an end.

Absence and absence type
   An absence has a start and an end and names a type of its job. The type has a
   label, a color and flags such as ``is_sick_day`` and ``is_holiday``.

Contingent
   Names an absence type of a job and holds an ``amount`` and numbers per year.
   How the app calculates or uses these numbers is not confirmed.

Work plan
   Applies to a job from a start, optionally up to an end. Holds hours per
   weekday and further values such as pauses, an hourly wage and a monthly
   salary.

Location
   Coordinates and a radius, with an action for entering and one for leaving.

Preference
   A key and a value, global or for one job.

Strain level
   An integer stored with each timer (``Timer.strain_level``, JSON key
   ``strainLevel``). Its scale and meaning are unknown; ``-1`` is handed out as
   it is.

Loading
-------

* :func:`~stempeluhr.load_backup` and :meth:`Backup.from_file()
  <stempeluhr.Backup.from_file>` read a file.
* :meth:`Backup.from_json() <stempeluhr.Backup.from_json>` takes JSON text as
  ``str`` or ``bytes``.
* :meth:`Backup.from_dict() <stempeluhr.Backup.from_dict>` takes an already
  parsed JSON object.

The five metadata keys (``os``, ``device``, ``bundleVersion``, ``version``,
``marketingVersion``) are required. Every top-level collection may be missing
or ``null`` and is then empty. See :doc:`backup-format` for the keys of the
entries.

Immutable objects in file order
-------------------------------

All models are frozen dataclasses. Collections are tuples, and mappings that
come from the file are read-only, so you can pass a backup around without
copying it. Assigning to a field raises
:class:`dataclasses.FrozenInstanceError`.

Nothing is sorted. Every collection and every query keeps the order of the
file, which is not necessarily chronological. Sort yourself when the order
matters.

Lookups
-------

:meth:`~stempeluhr.Backup.job`, :meth:`~stempeluhr.Backup.location`,
:meth:`~stempeluhr.Backup.absence_type` and
:meth:`~stempeluhr.Backup.preference` return one entry or ``None``. If the file
holds duplicates, the first one in file order wins.

Dates and times
---------------

Every :class:`~datetime.datetime` is timezone-aware and in UTC, whatever offset
the file used. A day or a month in your time zone does not start at midnight
UTC, so convert before you group or compare dates:

.. code-block:: python

   from zoneinfo import ZoneInfo

   local_start = timer.start.astimezone(ZoneInfo("Europe/Berlin"))

Calculate durations with the UTC values, before you convert them. Subtracting
two datetimes that share one :class:`~zoneinfo.ZoneInfo` compares wall-clock
times and ignores a change to or from summer time in between.

Timers also carry the names of their time zones as plain strings
(``start_timezone``, ``end_timezone``). The library does not apply them.

Lenient schema
--------------

The app may add data in newer versions. The library keeps what it does not
know instead of failing:

* **Unknown keys** are kept in the ``extra`` mapping of the model, or of
  :class:`~stempeluhr.Backup` for top-level keys.
  :class:`~stempeluhr.BackupInfo` and :class:`~stempeluhr.WorkPlanOptions` have
  no ``extra``: their unknown keys end up in ``Backup.extra`` and
  ``WorkPlan.extra``. ``extra`` is not part of equality, hashing or ``repr``.
* **Unknown enumeration values** become the ``UNKNOWN`` member. The string of
  the file stays available, for example in ``Timer.kind_raw``.
* **Collections of unknown shape** (``tags``, ``dayData``,
  ``exportDefinitionTemplates``, ``scheduledNotifications``, ``overtimes``) are
  kept as :data:`~stempeluhr.RawRecord` tuples: read-only mappings with the
  keys of the file. The ``pauses`` of work plans and work days are raw
  mappings, too.

Being lenient does not extend to known keys: a missing required key or a value
of the wrong type raises an error.

References
----------

Entries refer to each other, for example a timer to its job. Loading does not
check these references, so a backup with a dangling reference loads fine and
the lookup returns ``None``. Call :meth:`~stempeluhr.Backup.validate` if you
want an error instead. It stops at the first dangling reference.

``Timer.tag_ids`` cannot be resolved by the library and is not checked, because
the schema of the tags is unknown.

Copying and serializing
-----------------------

``Backup`` and all models support :mod:`pickle`, :func:`copy.copy`,
:func:`copy.deepcopy`, :func:`dataclasses.asdict` and
:func:`dataclasses.replace`. ``replace`` creates a changed copy in memory; the
file is not touched. Only unpickle data you trust.

``asdict`` keeps datetimes, enumerations and read-only mappings as they are, so
converting to JSON needs a converter, see :doc:`guides/data`.

Limiting the input size
-----------------------

A backup is read completely into memory. To refuse oversized input, such as an
upload, pass ``max_bytes`` to :func:`~stempeluhr.load_backup`,
``Backup.from_file`` or ``Backup.from_json``. The default is no limit.
``Backup.from_dict`` has no limit, because its input is parsed already.

Errors
------

Every error that the loaders raise for the content of a backup derives from
:class:`~stempeluhr.BackupError`:

* :class:`~stempeluhr.BackupFileError`: the input cannot be read, is too large,
  cannot be decoded or is not JSON.
* :class:`~stempeluhr.BackupFormatError`: the JSON does not have the expected
  structure. Its ``path`` names the location, such as ``timers[1].startDate``.
  The subclasses are :class:`~stempeluhr.MissingFieldError`,
  :class:`~stempeluhr.InvalidValueError` and
  :class:`~stempeluhr.UnresolvedReferenceError`.

Wrong arguments of your own code, such as a negative ``max_bytes`` or a naive
datetime, raise the usual :class:`TypeError` or :class:`ValueError`.

The messages of the library's errors name the location and the kind of a
problem, never a value from the backup.

.. warning::

   The chained exception (``__cause__``) comes from Python itself and may hold
   backup content, for example the whole document in
   :class:`json.JSONDecodeError`. A full traceback can show parts of it. Log
   ``str(error)`` instead of the traceback if the content is private.
