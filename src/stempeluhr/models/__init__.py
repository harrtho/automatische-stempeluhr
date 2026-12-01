#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Immutable models of the backup file contents."""

from __future__ import annotations

from stempeluhr.models.absence import Absence, AbsenceType
from stempeluhr.models.contingent import Contingent, ContingentYearEntry
from stempeluhr.models.job import Job
from stempeluhr.models.location import Location
from stempeluhr.models.meta import BackupInfo, Migration
from stempeluhr.models.preference import Preference
from stempeluhr.models.raw import RawRecord
from stempeluhr.models.timer import Timer
from stempeluhr.models.workplan import MonthDay, WorkDay, WorkPlan, WorkPlanOptions

__all__ = [
    "Absence",
    "AbsenceType",
    "BackupInfo",
    "Contingent",
    "ContingentYearEntry",
    "Job",
    "Location",
    "Migration",
    "MonthDay",
    "Preference",
    "RawRecord",
    "Timer",
    "WorkDay",
    "WorkPlan",
    "WorkPlanOptions",
]
