automatische-stempeluhr
=======================

``stempeluhr`` is a Python library that reads the JSON backup file of the
`iOS app <https://apps.apple.com/app/id1069297398>`__
`Automatische StempelUhr <https://stempeluhr.io>`__.

It parses a backup into immutable objects: jobs, work timers and pauses,
absences, work plans, locations, contingents and preferences.

The library is strictly read-only. It never writes or modifies a backup, and it
does not evaluate anything: there are no durations, overtime or target hours.
Your code does these calculations on the parsed data.

.. toctree::
   :maxdepth: 2
   :caption: Getting started

   installation
   quickstart
   concepts

.. toctree::
   :maxdepth: 2
   :caption: Using the library

   guides/index

.. toctree::
   :maxdepth: 2
   :caption: Reference

   reference/index
   backup-format
   changelog
