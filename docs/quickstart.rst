Quick start
===========

Get a backup file from the app and read it with
:func:`~stempeluhr.load_backup`. The result is a :class:`~stempeluhr.Backup`
that holds everything in the file:

.. literalinclude:: examples/overview.py
   :language: python
   :start-after: # [start]

Run the script with the path of a backup file:

.. code-block:: sh

   python overview.py backup.json

For the sample backup of these pages it prints:

.. literalinclude:: examples/output/overview.txt
   :language: text

From a job to its timers
------------------------

Jobs and timers are separate lists. Every timer carries the id of its job, and
:meth:`~stempeluhr.Backup.timers_for_job` returns the timers and pauses of one
job. ``end`` is ``None`` while a timer is running.

.. literalinclude:: examples/job_timers.py
   :language: python
   :start-after: # [start]

.. literalinclude:: examples/output/job_timers.txt
   :language: text

About the examples
------------------

The scripts on these pages take the path of a backup file as their only
argument, except for the tests of your own code, which need no file. The output
shown below a script comes from
:download:`sample-backup.json <examples/sample-backup.json>`, a small file with
made-up data. The scripts are run by the test suite of the library.

If your console cannot show some characters of your names or comments, set the
environment variable ``PYTHONUTF8=1``.

Adapt the examples to your file
-------------------------------

The scripts run on any readable backup, but some hold values that you should
adapt to your own file:

* **Time zone:** ``ZONE``, or ``berlin`` in ``net_working_time.py``, is
  ``Europe/Berlin``.
* **Dates:** the ranges and days in ``main`` lie in 2025 and 2026, mostly in
  March and April 2026.
* **Jobs:** ``month_by_day.py`` shows the first job only, ``planned_hours.py``
  and ``preferences.py`` the first two.
* **Preference keys:** ``preference.a`` to ``preference.e`` in
  ``preferences.py`` are made up. The script first lists the keys of your file.
* **Size limit:** ``MAX_BYTES`` in ``untrusted_upload.py``.

Where to go next
----------------

* :doc:`concepts` explains how the objects behave.
* :doc:`reference/index` lists every class and method.
