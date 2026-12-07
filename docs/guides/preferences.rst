Preferences
===========

A :class:`~stempeluhr.Preference` has a ``key``, an optional ``job_id`` and a
``value``. A global preference has no ``job_id``.
:meth:`~stempeluhr.Backup.preference` looks up exactly the key and job you ask
for.

The ``value`` is a string that holds JSON, so the text ``Text A`` is stored with
its quotes. Read it with:

* :attr:`~stempeluhr.Preference.decoded` for whatever the JSON holds;
* :meth:`~stempeluhr.Preference.as_bool`,
  :meth:`~stempeluhr.Preference.as_int`,
  :meth:`~stempeluhr.Preference.as_float` or
  :meth:`~stempeluhr.Preference.as_str` to also check the type. A boolean is
  never a number, ``as_int`` rejects ``1.0``, and ``as_float`` accepts an
  integer.

A value of the wrong type, or one that is not JSON, raises
:class:`~stempeluhr.InvalidValueError` with the path ``value``. This happens
when you read the value, not when you load the backup.

The library does not interpret any preference key. The keys of the sample are
made up; list the keys of your backup to see which exist.

.. literalinclude:: ../examples/preferences.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/preferences.txt
   :language: text
