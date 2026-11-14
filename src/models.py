"""Domain models for Telecom Tower Crew Shift and Allowance Engine.

Matching official schema from 10 SECONDS evaluation specification (ECE-062 / E003).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, List, Dict


@dataclass(frozen=True)
class Technician:
    tech_id: str
    tech_name: str
    grade: str  # T1, T2, T3
    base_day_rate: float
    climb_cert_expiry: date
    mobile: str = ""

    def is_certified_on(self, visit_date: date) -> bool:
        """Certification is valid up to and including climb_cert_expiry."""
        return visit_date <= self.climb_cert_expiry


@dataclass(frozen=True)
class Site:
    site_id: str
    site_name: str
    tower_type: str  # GBT, RTT
    height_m: float
    distance_km: float
    city: str = ""


@dataclass
class Visit:
    line_number: int
    visit_id: str
    tech_id: str
    site_id: str
    check_in: datetime
    check_out: datetime
    climbed: bool

    @property
    def work_date(self) -> date:
        """A visit belongs to the calendar date of its check_in."""
        return self.check_in.date()

    @property
    def onsite_minutes(self) -> int:
        delta = self.check_out - self.check_in
        return int(delta.total_seconds() // 60)

    def overlaps_with(self, other: Visit) -> bool:
        """Check half-open interval overlap [start, end)."""
        return max(self.check_in, other.check_in) < min(self.check_out, other.check_out)


@dataclass
class VisitAllowance:
    visit_id: str
    tech_id: str
    site_id: str
    work_date: date
    onsite_minutes: int
    night_hours: int
    night_allowance: float
    climb_allowance: float
    climb_status: str  # PAID, NOT_CLIMBED, UNCERTIFIED_CLIMB, GRADE_VIOLATION, EXCESS_CLIMB
    check_in: datetime = field(repr=False)


@dataclass
class WeeklyStatement:
    week_start: date
    tech_id: str
    grade: str
    days_worked: int
    day_rate_total: float
    night_total: float
    climb_total: float
    travel_total: float
    gross_total: float
    paid_climbs: int
    onsite_hours: float
    flags: str  # OVERTIME_LIMIT or NONE


@dataclass
class ExceptionItem:
    date: date
    tech_id: str
    visit_id: str
    code: str  # UNCERTIFIED_CLIMB, GRADE_VIOLATION, EXCESS_CLIMB, OVERTIME_LIMIT
    detail: str


@dataclass
class ErrorItem:
    line_no: int
    visit_id: str
    reason: str
