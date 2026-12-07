Absences, contingents and work plans
====================================

The library hands out these entries as they are stored. It does not count
days, compute remaining contingents or target hours. Where the examples on this
page draw such conclusions, they are assumptions of the example, not facts about
the app.

Absences and their types
------------------------

An :class:`~stempeluhr.Absence` names its type in ``type_name``. The matching
:class:`~stempeluhr.AbsenceType` has that string as ``label`` and belongs to the
same job, so look it up with both:
:meth:`~stempeluhr.Backup.absence_type`.

.. literalinclude:: ../examples/absences_by_type.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/absences_by_type.txt
   :language: text

Be careful with the boundaries:

* ``start`` and ``end`` are stored as found, without normalisation. The end of a
  day may be ``23:59:59`` or ``23:59:00``.
* When ``is_utc`` is false, the meaning of the boundaries is unconfirmed.
* The example counts entries. One entry may cover several days.

Which absences cover a date or a month
--------------------------------------

To get calendar days, you have to decide how to read ``start`` and ``end``:

.. literalinclude:: ../examples/absences_by_day.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/absences_by_day.txt
   :language: text

The example makes these assumptions. None of them is confirmed for the app:

* If ``is_utc`` is true, the UTC dates of ``start`` and ``end`` are the calendar
  days. If it is false, their dates in your time zone are.
* Both the day of ``start`` and the day of ``end`` are covered.
* Every calendar day in between counts, including weekends and holidays.
* Half days (``full_day``, ``hours``, ``percentage``) are not distinguished.

Contingents
-----------

A :class:`~stempeluhr.Contingent` refers to an absence type of its job and
holds values per year in ``year_entries``. The meaning of the numbers is not
confirmed, so the example only prints them.

.. literalinclude:: ../examples/contingents.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/contingents.txt
   :language: text

Planned hours of a date
-----------------------

A :class:`~stempeluhr.WorkPlan` has a start, an optional end and, in
``options``, the planned hours per weekday.
:meth:`~stempeluhr.WorkPlanOptions.hours_for` takes a
:class:`~stempeluhr.Weekday`. The values of that enumeration are names, so map
the number of :meth:`datetime.date.weekday` yourself.

.. literalinclude:: ../examples/planned_hours.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/planned_hours.txt
   :language: text

The example makes these assumptions:

* The UTC values of ``start`` and ``end`` stand for dates in your time zone.
* The end date is inclusive.
* If several plans cover a date, the first one in file order counts.
* Only plans of type ``FIXED_WEEK`` are read. The plan of Job B has a type the
  library does not know.
* Absences, holidays and ``half_absence_days`` are not taken into account.

The unit of ``start_of_day`` is unconfirmed, and the library never converts it.
