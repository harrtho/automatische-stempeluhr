Backup file format
==================

This page lists how the keys of the backup file map to attributes. It describes
what the library reads, not an official specification of the app.

Rules
-----

* The file is one JSON object. Its keys are camelCase, the attributes
  snake_case.
* A key that is not required may be missing or ``null``; the attribute is then
  ``None``. A required key that is missing or ``null`` raises
  :class:`~stempeluhr.MissingFieldError`.
* A value of another JSON type raises
  :class:`~stempeluhr.InvalidValueError`. A boolean is not accepted as a number,
  and an *integer* has no fraction. A *number* may be an integer or a fraction,
  has to be finite and is read as ``float``.
* A *timestamp* is a string such as ``2026-03-02T08:00:00.000Z``: date and time
  separated by ``T``, optional fractions of a second (digits beyond the sixth
  are dropped) and ``Z`` or an offset like ``+01:00`` or ``+0100``. It is read
  as a UTC :class:`~datetime.datetime`.
* Keys not listed here are kept in ``extra``.

Quirks
------

* The year entries of a contingent are stored as ``contigentYearEntries``,
  without the ``n`` of "contingent". This is a typo in the data of the app. The
  library reads exactly this spelling, and the key is required. A contingent
  that only has the correct spelling, ``contingentYearEntries``, fails to load
  with :class:`~stempeluhr.MissingFieldError`. Next to the misspelled key, the
  correct spelling is an unknown key and ends up in ``extra``.
* The identifier of jobs and locations is stored as ``exportId`` and becomes
  ``job_id`` and ``location_id``. Other entries refer to it with ``jobId`` and
  ``locationId``.
* The options of a work plan are flat keys of the ``workPlans`` entry. The
  library groups them into ``WorkPlan.options``.
* ``timers`` is one flat list that holds work timers and pauses. ``type`` tells
  them apart.
* The ``value`` of a preference is a string that contains JSON.

Top level
---------

The metadata becomes :class:`~stempeluhr.BackupInfo`, the collections
attributes of :class:`~stempeluhr.Backup`. A missing or ``null`` collection
is an empty tuple. The version strings are not interpreted.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``os``
     - ``info.os``
     - string
     - yes
   * - ``device``
     - ``info.device``
     - string
     - yes
   * - ``bundleVersion``
     - ``info.bundle_version``
     - string
     - yes
   * - ``version``
     - ``info.version``
     - string
     - yes
   * - ``marketingVersion``
     - ``info.marketing_version``
     - string
     - yes
   * - ``jobs``
     - ``jobs``
     - list
     - no
   * - ``workPlans``
     - ``work_plans``
     - list
     - no
   * - ``absences``
     - ``absences``
     - list
     - no
   * - ``absenceTypes``
     - ``absence_types``
     - list
     - no
   * - ``timers``
     - ``timers``
     - list
     - no
   * - ``locations``
     - ``locations``
     - list
     - no
   * - ``contingents``
     - ``contingents``
     - list
     - no
   * - ``preferences``
     - ``preferences``
     - list
     - no
   * - ``migrations``
     - ``migrations``
     - list
     - no
   * - ``tags``
     - ``tags``
     - list of objects
     - no
   * - ``dayData``
     - ``day_data``
     - list of objects
     - no
   * - ``exportDefinitionTemplates``
     - ``export_definition_templates``
     - list of objects
     - no
   * - ``scheduledNotifications``
     - ``scheduled_notifications``
     - list of objects
     - no
   * - ``overtimes``
     - ``overtimes``
     - list of objects
     - no

jobs
----

:class:`~stempeluhr.Job`

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``exportId``
     - ``job_id``
     - string
     - yes
   * - ``name``
     - ``name``
     - string
     - yes
   * - ``isActive``
     - ``is_active``
     - boolean
     - yes
   * - ``colorHex``
     - ``color_hex``
     - string
     - yes
   * - ``createdAt``
     - ``created_at``
     - timestamp
     - yes

timers
------

:class:`~stempeluhr.Timer`. ``type`` is ``timer`` or ``pause``; any other
string gives the kind ``UNKNOWN``.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``type``
     - ``kind``, ``kind_raw``
     - string
     - yes
   * - ``startDate``
     - ``start``
     - timestamp
     - yes
   * - ``endDate``
     - ``end``
     - timestamp
     - no
   * - ``startDateTimezone``
     - ``start_timezone``
     - string
     - no
   * - ``endDateTimezone``
     - ``end_timezone``
     - string
     - no
   * - ``isAutoStart``
     - ``is_auto_start``
     - boolean
     - yes
   * - ``isAutoEnd``
     - ``is_auto_end``
     - boolean
     - yes
   * - ``comment``
     - ``comment``
     - string
     - no
   * - ``createdAt``
     - ``created_at``
     - timestamp
     - yes
   * - ``updatedAt``
     - ``updated_at``
     - timestamp
     - no
   * - ``tagIds``
     - ``tag_ids``
     - list of strings
     - yes
   * - ``locationId``
     - ``location_id``
     - string
     - no
   * - ``strainLevel``
     - ``strain_level``
     - integer
     - yes
   * - ``jobId``
     - ``job_id``
     - string
     - yes

locations
---------

:class:`~stempeluhr.Location`. ``onEnter`` and ``onExit`` are ``none``,
``startTimer`` or ``stopTimer``; any other string gives ``UNKNOWN``.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``exportId``
     - ``location_id``
     - string
     - yes
   * - ``name``
     - ``name``
     - string
     - yes
   * - ``colorHex``
     - ``color_hex``
     - string
     - yes
   * - ``isArchived``
     - ``is_archived``
     - boolean
     - yes
   * - ``isDefault``
     - ``is_default``
     - boolean
     - yes
   * - ``latitude``
     - ``latitude``
     - number
     - yes
   * - ``longitude``
     - ``longitude``
     - number
     - yes
   * - ``radius``
     - ``radius``
     - number
     - yes
   * - ``minimumMinutes``
     - ``minimum_minutes``
     - integer
     - yes
   * - ``onEnter``
     - ``on_enter``, ``on_enter_raw``
     - string
     - yes
   * - ``onExit``
     - ``on_exit``, ``on_exit_raw``
     - string
     - yes
   * - ``onEnterMinuteOffset``
     - ``on_enter_minute_offset``
     - integer
     - yes
   * - ``onExitMinuteOffset``
     - ``on_exit_minute_offset``
     - integer
     - yes
   * - ``onEnterTrackNonWorkingDays``
     - ``on_enter_track_non_working_days``
     - boolean
     - yes
   * - ``onExitTrackNonWorkingDays``
     - ``on_exit_track_non_working_days``
     - boolean
     - yes
   * - ``jobId``
     - ``job_id``
     - string
     - yes

absenceTypes
------------

:class:`~stempeluhr.AbsenceType`

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``label``
     - ``label``
     - string
     - yes
   * - ``systemImage``
     - ``system_image``
     - string
     - yes
   * - ``colorHex``
     - ``color_hex``
     - string
     - yes
   * - ``icon``
     - ``icon``
     - string
     - no
   * - ``fullDay``
     - ``full_day``
     - boolean
     - yes
   * - ``hours``
     - ``hours``
     - number
     - no
   * - ``percentage``
     - ``percentage``
     - number
     - yes
   * - ``isPercentage``
     - ``is_percentage``
     - boolean
     - yes
   * - ``isSickDay``
     - ``is_sick_day``
     - boolean
     - yes
   * - ``isHoliday``
     - ``is_holiday``
     - boolean
     - yes
   * - ``reduceTargetHours``
     - ``reduce_target_hours``
     - boolean
     - yes
   * - ``fillUpRestOfTheDay``
     - ``fill_up_rest_of_the_day``
     - boolean
     - yes
   * - ``jobId``
     - ``job_id``
     - string
     - yes

absences
--------

:class:`~stempeluhr.Absence`. ``type`` holds the ``label`` of an absence
type of the same job.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``type``
     - ``type_name``
     - string
     - yes
   * - ``auto``
     - ``automatic``
     - boolean
     - yes
   * - ``isUTC``
     - ``is_utc``
     - boolean
     - yes
   * - ``name``
     - ``name``
     - string
     - no
   * - ``jobId``
     - ``job_id``
     - string
     - yes
   * - ``createdAt``
     - ``created_at``
     - timestamp
     - yes
   * - ``updatedAt``
     - ``updated_at``
     - timestamp
     - no
   * - ``start``
     - ``start``
     - timestamp
     - yes
   * - ``end``
     - ``end``
     - timestamp
     - yes

contingents
-----------

:class:`~stempeluhr.Contingent`

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``name``
     - ``name``
     - string
     - yes
   * - ``amount``
     - ``amount``
     - number
     - yes
   * - ``absenceTypeName``
     - ``absence_type_name``
     - string
     - yes
   * - ``ignoredAbsenceTypeNames``
     - ``ignored_absence_type_names``
     - list of strings
     - yes
   * - ``contigentYearEntries``
     - ``year_entries``
     - list of objects
     - yes
   * - ``createdAt``
     - ``created_at``
     - timestamp
     - yes
   * - ``jobId``
     - ``job_id``
     - string
     - yes

contigentYearEntries
~~~~~~~~~~~~~~~~~~~~

:class:`~stempeluhr.ContingentYearEntry`

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``year``
     - ``year``
     - integer
     - yes
   * - ``contingentValue``
     - ``contingent_value``
     - number
     - yes
   * - ``calculated``
     - ``calculated``
     - number
     - yes
   * - ``userValue``
     - ``user_value``
     - number
     - no

workPlans
---------

:class:`~stempeluhr.WorkPlan`. The only known ``type`` is ``fixedWeek``;
any other string gives ``UNKNOWN``. The shape of ``pauses`` is unknown, the
objects are kept raw.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``name``
     - ``name``
     - string
     - no
   * - ``type``
     - ``work_plan_type``, ``work_plan_type_raw``
     - string
     - yes
   * - ``start``
     - ``start``
     - timestamp
     - yes
   * - ``end``
     - ``end``
     - timestamp
     - no
   * - ``checkPauseOnLaunch``
     - ``check_pause_on_launch``
     - boolean
     - yes
   * - ``startOfDay``
     - ``start_of_day``
     - integer
     - yes
   * - ``pauses``
     - ``pauses``
     - list of objects
     - yes
   * - ``jobId``
     - ``job_id``
     - string
     - yes
   * - ``dayCount``
     - ``options.day_count``
     - integer
     - yes
   * - ``days``
     - ``options.days``
     - list of objects
     - yes
   * - ``hours``
     - ``options.hours``
     - number
     - yes
   * - ``criticalMaxHoursPerDay``
     - ``options.critical_max_hours_per_day``
     - number
     - yes
   * - ``hourlyWage``
     - ``options.hourly_wage``
     - number
     - yes
   * - ``monthlySalary``
     - ``options.monthly_salary``
     - number
     - yes
   * - ``halfAbsenceDays``
     - ``options.half_absence_days``
     - list of objects
     - yes

days
~~~~

:class:`~stempeluhr.WorkDay`. ``weekday`` is an English name in lower case.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``weekday``
     - ``weekday``, ``weekday_raw``
     - string
     - yes
   * - ``hours``
     - ``hours``
     - number
     - yes
   * - ``pauses``
     - ``pauses``
     - list of objects
     - yes

halfAbsenceDays
~~~~~~~~~~~~~~~

:class:`~stempeluhr.MonthDay`. The ranges of the values are not checked.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``month``
     - ``month``
     - integer
     - yes
   * - ``day``
     - ``day``
     - integer
     - yes

preferences
-----------

:class:`~stempeluhr.Preference`. A preference without ``jobId`` is global.

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``key``
     - ``key``
     - string
     - yes
   * - ``value``
     - ``value``
     - string
     - yes
   * - ``jobId``
     - ``job_id``
     - string
     - no

migrations
----------

:class:`~stempeluhr.Migration`

.. list-table::
   :header-rows: 1
   :widths: 34 30 24 12

   * - JSON key
     - Attribute
     - JSON type
     - Required
   * - ``name``
     - ``name``
     - string
     - yes
   * - ``date``
     - ``date``
     - timestamp
     - yes

Unconfirmed semantics
---------------------

These values are handed out as found in the file. Their meaning is not
confirmed:

* the unit of ``startOfDay`` of a work plan;
* a ``strainLevel`` of ``-1``;
* the ``end`` times of absences (a day may end at ``23:59:59`` or
  ``23:59:00``);
* the boundaries of absences with ``isUTC`` set to false;
* the content of ``tags``, ``dayData``, ``exportDefinitionTemplates``,
  ``scheduledNotifications``, ``overtimes`` and ``pauses``. ``tagIds`` of a
  timer cannot be resolved, because the schema of the tags is unknown.
