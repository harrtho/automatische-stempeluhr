Timers and pauses
=================

Work timers and pauses are :class:`~stempeluhr.Timer` entries of one flat list,
:attr:`Backup.timers <stempeluhr.Backup.timers>`. ``Timer.kind`` tells them
apart, ``Backup.work_timers`` and ``Backup.pause_timers`` filter for you. A
pause does not point to the work timer it interrupts.

Datetimes are in UTC and the list is in file order, so convert and sort where
you need to.

.. important::

   Calculate durations with the UTC values, as the library hands them out, and
   convert to local time only to group and display. If you subtract two aware
   datetimes that share one :class:`~zoneinfo.ZoneInfo`, Python compares the
   wall-clock times and ignores that the offset may have changed in between. A
   timer over the start of summer time would then count one hour too much.

Active jobs and their timers
----------------------------

.. literalinclude:: ../examples/active_jobs.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/active_jobs.txt
   :language: text

One month in local time
-----------------------

:meth:`~stempeluhr.Backup.timers_between` selects the timers whose **start**
lies in the half-open range from ``start`` up to, but excluding, ``end``. The
bounds have to be timezone-aware; pass them in your time zone, so that the
month begins at local midnight. In the sample, the first timer of March starts
on 28 February in UTC.

.. literalinclude:: ../examples/month_by_day.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/month_by_day.txt
   :language: text

A timer belongs to the day on which it starts, even if it ends on a later one.
The script marks such an end.

Running timers and pauses
-------------------------

A running timer has no ``end``. :meth:`~stempeluhr.Backup.running_timers`
returns all of them, including running pauses.

.. literalinclude:: ../examples/running_and_pauses.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/running_and_pauses.txt
   :language: text

.. note::

   Which pause belongs to which timer is not stored in the backup. Matching them
   by job and time, as above, is an assumption of the example.

Net working time
----------------

The library does not calculate durations. This function does:

.. literalinclude:: ../examples/net_working_time.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/net_working_time.txt
   :language: text

It makes these assumptions. Check that they fit your evaluation:

* A work timer counts completely in the range in which it starts, even if it
  ends later.
* Only the part of a pause that overlaps a work timer is subtracted.
* Work timers of a job do not overlap each other, and neither do its pauses.
* Running timers, running pauses and timers of unknown kind are ignored.

Net time per day and week
-------------------------

.. literalinclude:: ../examples/net_time_per_period.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/net_time_per_period.txt
   :language: text

In addition to the assumptions above:

* A timer counts completely on the local day on which it starts. It is not split
  at midnight.
* Weeks are ISO weeks, which start on Monday. A week at the border of the range
  holds only the days inside the range.
* Days and weeks without a counted timer are not listed.

Timers that overlap a range
---------------------------

``timers_between`` looks at the start only. There is deliberately no overlap
query, because the answer depends on how you treat running timers and the
borders of the range. Select from the timers yourself:

.. literalinclude:: ../examples/overlapping_timers.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/overlapping_timers.txt
   :language: text

Timers per location
-------------------

A :class:`~stempeluhr.Location` belongs to a job and names an action for
entering and one for leaving it. A timer may refer to a location with
``location_id``.

.. literalinclude:: ../examples/timers_by_location.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/timers_by_location.txt
   :language: text

The sample holds an action that the library does not know. It becomes
:attr:`LocationAction.UNKNOWN <stempeluhr.LocationAction.UNKNOWN>`, and
``on_exit_raw`` keeps the string of the file.
