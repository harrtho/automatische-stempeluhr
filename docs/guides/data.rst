Checking and processing data
============================

Find dangling references
------------------------

Entries refer to each other by identifier or label. Loading does not check
this, :meth:`~stempeluhr.Backup.validate` does. It raises
:class:`~stempeluhr.UnresolvedReferenceError` at the first reference that points
to nothing. ``Timer.tag_ids`` is not checked.

.. literalinclude:: ../examples/validate_references.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/validate_references.txt
   :language: text

Data the library does not model
-------------------------------

Unknown keys, unknown enumeration values and the collections of unknown shape
stay available, see :doc:`/concepts`. What they mean is up to the app.

.. literalinclude:: ../examples/unknown_data.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/unknown_data.txt
   :language: text

Export to CSV
-------------

The library writes nothing, but your code can. This script prints CSV:

.. literalinclude:: ../examples/csv_export.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/csv_export.txt
   :language: text

The output is UTF-8. Some spreadsheets only detect that if the file starts with
a byte order mark; write the file with ``encoding="utf-8-sig"`` for them. To
write a file instead of standard output, open it with ``newline=""`` and that
encoding.

Names, comments and kinds are free text, and a spreadsheet may run some of it
as a formula. ``safe_cell`` therefore puts an apostrophe in front of text that
starts with ``=``, ``+``, ``-`` or ``@``, with the full-width form of one of
these, or with a tab, a carriage return or a line feed. Leave it out if no
spreadsheet will open the file.

Convert to JSON
---------------

:func:`dataclasses.asdict` turns a model, or the whole backup, into
dictionaries. Datetimes, enumerations and read-only mappings stay what they are,
so :func:`json.dumps` needs a converter:

.. literalinclude:: ../examples/to_json.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/to_json.txt
   :language: text

The result uses the attribute names of the models. It is not the format of the
backup file, and the app cannot read it.

Test your own code
------------------

:meth:`Backup.from_dict() <stempeluhr.Backup.from_dict>` builds a backup from a
dictionary, so your tests need no file and no real data.

.. literalinclude:: ../examples/testing_your_code.py
   :language: python
   :start-after: # [start]
   :end-before: # [end]

A test runner such as pytest finds and runs the two ``test_`` functions. The
test suite of this documentation calls them too, and reports:

.. literalinclude:: ../examples/output/testing_your_code.txt
   :language: text
