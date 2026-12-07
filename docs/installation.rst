Installation
============

Install the package from PyPI:

.. code-block:: sh

   pip install automatische-stempeluhr

In a project managed with `uv <https://docs.astral.sh/uv/>`__:

.. code-block:: sh

   uv add automatische-stempeluhr

The distribution is called ``automatische-stempeluhr``, the package you import
is ``stempeluhr``:

.. code-block:: python

   import stempeluhr

   print(stempeluhr.__version__)

Requirements
------------

* Python 3.11 or newer.
* No runtime dependencies.

Time zones on Windows
---------------------

All datetimes of the library are in UTC. To show them in local time, you will
probably use :mod:`zoneinfo`. Windows has no time zone database that
:mod:`zoneinfo` can read, so install the ``tzdata`` package there:

.. code-block:: sh

   pip install tzdata
