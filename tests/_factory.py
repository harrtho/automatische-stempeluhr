#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Builders for synthetic backup data used by the tests.

Only placeholder values are used here. Never copy data from a real backup.
"""

from __future__ import annotations

from typing import Any

JOB_ID = "00000000-0000-0000-0000-000000000001"


def make_migration(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``migrations`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "name": "Migration A",
        "date": "2026-01-01T00:00:00.000Z",
    }
    data.update(overrides)
    return data


def make_backup_info(**overrides: Any) -> dict[str, Any]:
    """Build the synthetic top-level scalars of a backup.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict with the metadata keys of the backup file.
    """
    data: dict[str, Any] = {
        "os": "OS A",
        "device": "Device A",
        "bundleVersion": "1",
        "version": "1",
        "marketingVersion": "1.0",
    }
    data.update(overrides)
    return data


def make_location(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``locations`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "exportId": "00000000-0000-0000-0000-0000000000B1",
        "name": "Location A",
        "colorHex": "#445566",
        "isArchived": False,
        "isDefault": False,
        "latitude": 1.0,
        "longitude": 1.0,
        "radius": 100.0,
        "minimumMinutes": 5,
        "onEnter": "startTimer",
        "onExit": "stopTimer",
        "onEnterMinuteOffset": 0,
        "onExitMinuteOffset": 0,
        "onEnterTrackNonWorkingDays": False,
        "onExitTrackNonWorkingDays": False,
        "jobId": JOB_ID,
    }
    data.update(overrides)
    return data


def make_preference(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic, global ``preferences`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "key": "preference.a",
        "value": "true",
        "jobId": None,
    }
    data.update(overrides)
    return data


def make_job(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``jobs`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "exportId": JOB_ID,
        "name": "Job A",
        "colorHex": "#000000",
        "isActive": True,
        "createdAt": "2026-01-01T00:00:00.000Z",
    }
    data.update(overrides)
    return data


def make_absence_type(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``absenceTypes`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "label": "Vacation A",
        "systemImage": "sun.max",
        "colorHex": "#112233",
        "icon": None,
        "fullDay": True,
        "hours": None,
        "percentage": 100,
        "isPercentage": True,
        "isSickDay": False,
        "isHoliday": False,
        "reduceTargetHours": True,
        "fillUpRestOfTheDay": False,
        "jobId": JOB_ID,
    }
    data.update(overrides)
    return data


def make_absence(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``absences`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "type": "Vacation A",
        "auto": False,
        "isUTC": True,
        "name": None,
        "jobId": JOB_ID,
        "createdAt": "2026-01-01T00:00:00.000Z",
        "updatedAt": None,
        "start": "2026-02-01T00:00:00.000Z",
        "end": "2026-02-01T23:59:59.000Z",
    }
    data.update(overrides)
    return data


def make_contingent_year_entry(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic entry of ``contingents[].contigentYearEntries``.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "year": 2026,
        "contingentValue": 30.0,
        "calculated": 25.0,
        "userValue": None,
    }
    data.update(overrides)
    return data


def make_contingent(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``contingents`` entry.

    The year entries use the misspelled key ``contigentYearEntries`` of the
    app's data.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "name": "Contingent A",
        "amount": 30.0,
        "absenceTypeName": "Vacation A",
        "ignoredAbsenceTypeNames": [],
        "contigentYearEntries": [make_contingent_year_entry()],
        "createdAt": "2026-01-01T00:00:00.000Z",
        "jobId": JOB_ID,
    }
    data.update(overrides)
    return data


def make_timer(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic, finished ``timers`` entry.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "type": "timer",
        "startDate": "2026-03-02T08:00:00.000Z",
        "endDate": "2026-03-02T16:00:00.000Z",
        "startDateTimezone": "Europe/Berlin",
        "endDateTimezone": "Europe/Berlin",
        "isAutoStart": False,
        "isAutoEnd": False,
        "comment": None,
        "createdAt": "2026-03-02T08:00:01.000Z",
        "updatedAt": None,
        "tagIds": [],
        "locationId": None,
        "strainLevel": 0,
        "jobId": JOB_ID,
    }
    data.update(overrides)
    return data


def make_work_day(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic entry of ``workPlans[].days``.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "weekday": "monday",
        "hours": 8.0,
        "pauses": [],
    }
    data.update(overrides)
    return data


def make_work_plan(**overrides: Any) -> dict[str, Any]:
    """Build a synthetic ``workPlans`` entry with flat option keys.

    Args:
        **overrides: Keys replacing or extending the default entry.

    Returns:
        A new dict in the JSON shape of the backup file.
    """
    data: dict[str, Any] = {
        "type": "fixedWeek",
        "dayCount": 2,
        "hours": 16.0,
        "hourlyWage": 10.0,
        "monthlySalary": 1000.0,
        "criticalMaxHoursPerDay": 10.0,
        "startOfDay": 0,
        "start": "2026-01-01T00:00:00.000Z",
        "end": None,
        "checkPauseOnLaunch": False,
        "pauses": [],
        "days": [
            make_work_day(weekday="monday"),
            make_work_day(weekday="tuesday"),
        ],
        "halfAbsenceDays": [{"day": 24, "month": 12}],
        "jobId": JOB_ID,
    }
    data.update(overrides)
    return data


LOCATION_ID = "00000000-0000-0000-0000-0000000000B1"


def make_backup_dict(**overrides: Any) -> dict[str, Any]:
    """Build a consistent synthetic backup with one entry per collection.

    All ``jobId`` values, the timer location and the absence type labels
    resolve, so ``Backup.validate`` passes.

    Args:
        **overrides: Keys replacing or extending the default backup.

    Returns:
        A new dict in the JSON shape of the whole backup file.
    """
    data: dict[str, Any] = make_backup_info()
    data.update(
        {
            "jobs": [make_job()],
            "workPlans": [make_work_plan()],
            "absences": [make_absence()],
            "absenceTypes": [make_absence_type()],
            "timers": [make_timer(locationId=LOCATION_ID)],
            "locations": [make_location(exportId=LOCATION_ID)],
            "contingents": [make_contingent()],
            "preferences": [make_preference()],
            "migrations": [make_migration()],
            "tags": [{"name": "Tag A"}],
            "dayData": [{"day": "2026-01-01"}],
            "exportDefinitionTemplates": [{"name": "Template A"}],
            "scheduledNotifications": [{"id": "Notification A"}],
            "overtimes": [{"value": 1}],
        }
    )
    data.update(overrides)
    return data
