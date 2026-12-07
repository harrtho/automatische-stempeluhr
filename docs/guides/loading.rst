Loading and errors
==================

The :doc:`/quickstart` shows how to load a backup file and print what it
holds. This page covers input that may be broken or hostile.

Handle errors
-------------

Catch :class:`~stempeluhr.BackupFileError` for input that cannot be read as
JSON, and :class:`~stempeluhr.BackupFormatError` for JSON that does not look
like a backup. Catch their base class :class:`~stempeluhr.BackupError` to
handle both alike.

A format error says where the problem is: ``path`` names the location,
``message`` the problem, and ``str(error)`` joins the two.

.. literalinclude:: ../examples/error_handling.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/error_handling.txt
   :language: text

Check an untrusted upload
-------------------------

If the backup comes from someone else, for example as an upload to a web
service, pass ``max_bytes``. Larger input is refused before it is parsed. You
do not need a temporary file: :meth:`Backup.from_json()
<stempeluhr.Backup.from_json>` takes the bytes.

.. literalinclude:: ../examples/untrusted_upload.py
   :language: python
   :start-after: # [start]

.. literalinclude:: ../examples/output/untrusted_upload.txt
   :language: text

``max_bytes`` limits what the library parses, not what your program receives.
Limit the size of the upload where you accept it, too.

For a file on disk, :func:`~stempeluhr.load_backup` takes the same argument. It
checks the size of the file and never reads more than ``max_bytes + 1`` bytes:

.. code-block:: python

   backup = load_backup("backup.json", max_bytes=5_000_000)

A file has to be UTF-8, with or without a byte order mark. Bytes passed to
``Backup.from_json`` may also be UTF-16 or UTF-32; a ``str`` must not start
with a byte order mark.
