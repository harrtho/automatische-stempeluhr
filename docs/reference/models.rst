Models
======

All models are frozen dataclasses. You get them from a
:class:`~stempeluhr.Backup`. Each model also has a ``from_dict`` class method
that parses a single JSON object, for example in your tests.

Metadata
--------

.. autoclass:: stempeluhr.BackupInfo
   :members:

.. autoclass:: stempeluhr.Migration
   :members:

Jobs and timers
---------------

.. autoclass:: stempeluhr.Job
   :members:

.. autoclass:: stempeluhr.Timer
   :members:

.. autoclass:: stempeluhr.Location
   :members:

Absences and contingents
------------------------

.. autoclass:: stempeluhr.AbsenceType
   :members:

.. autoclass:: stempeluhr.Absence
   :members:

.. autoclass:: stempeluhr.Contingent
   :members:

.. autoclass:: stempeluhr.ContingentYearEntry
   :members:

Work plans
----------

.. autoclass:: stempeluhr.WorkPlan
   :members:

.. autoclass:: stempeluhr.WorkPlanOptions
   :members:

.. autoclass:: stempeluhr.WorkDay
   :members:

.. autoclass:: stempeluhr.MonthDay
   :members:

Preferences
-----------

.. autoclass:: stempeluhr.Preference
   :members:

Raw records
-----------

.. py:type:: stempeluhr.RawRecord

   Alias of ``collections.abc.Mapping[str, typing.Any]``.

   A record of a collection whose schema is unknown (``tags``, ``dayData``,
   ``exportDefinitionTemplates``, ``scheduledNotifications``, ``overtimes``).
   It is a read-only mapping with the keys of the JSON object; nested objects
   are read-only mappings and nested lists are tuples. The shape may change once
   typed models replace it.
