Enumerations
============

The value of an enumeration member is the string found in the backup. An
unrecognised string does not raise an error: it becomes ``UNKNOWN``, and the
model keeps the original string.

.. autoclass:: stempeluhr.TimerKind
   :members:

   .. automethod:: stempeluhr.TimerKind.from_raw

.. autoclass:: stempeluhr.Weekday
   :members:

   .. automethod:: stempeluhr.Weekday.from_raw

.. autoclass:: stempeluhr.WorkPlanType
   :members:

   .. automethod:: stempeluhr.WorkPlanType.from_raw

.. autoclass:: stempeluhr.LocationAction
   :members:

   .. automethod:: stempeluhr.LocationAction.from_raw
