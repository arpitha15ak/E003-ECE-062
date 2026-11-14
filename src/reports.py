"""Reporting and CSV output generation for Telecom Tower Crew Shift and Allowance Engine.

Matching official schemas from 10 SECONDS evaluation specification.
"""

from __future__ import annotations
import csv
import io
from datetime import date
from typing import List, Optional

from src.models import (
    VisitAllowance,
    WeeklyStatement,
    ExceptionItem,
    ErrorItem,
)


def format_money(val: float) -> str:
    """Format money as plain decimal with 2 decimal places."""
    return f"{val:.2f}"


def format_hours(val: float) -> str:
    """Format hours with 2 decimal places."""
    return f"{val:.2f}"


def export_visit_allowances_csv(visits: List[VisitAllowance]) -> str:
    """Produce visit_allowances.csv.

    One row per accepted visit, sorted by tech_id then check_in.
    Columns: visit_id,tech_id,site_id,work_date,onsite_minutes,night_hours,night_allowance,climb_allowance,climb_status
    """
    sorted_visits = sorted(visits, key=lambda v: (v.tech_id, v.check_in))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow([
        "visit_id",
        "tech_id",
        "site_id",
        "work_date",
        "onsite_minutes",
        "night_hours",
        "night_allowance",
        "climb_allowance",
        "climb_status",
    ])
    for v in sorted_visits:
        writer.writerow([
            v.visit_id,
            v.tech_id,
            v.site_id,
            v.work_date.strftime("%Y-%m-%d"),
            v.onsite_minutes,
            v.night_hours,
            format_money(v.night_allowance),
            format_money(v.climb_allowance),
            v.climb_status,
        ])
    return out.getvalue()


def export_weekly_statement_csv(statements: List[WeeklyStatement]) -> str:
    """Produce weekly_statement.csv.

    One row per technician per week (also for weeks with no visits, all zero),
    sorted by week_start then tech_id.
    Columns: week_start,tech_id,grade,days_worked,day_rate_total,night_total,climb_total,travel_total,gross_total,paid_climbs,onsite_hours,flags
    """
    sorted_stmts = sorted(statements, key=lambda s: (s.week_start, s.tech_id))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow([
        "week_start",
        "tech_id",
        "grade",
        "days_worked",
        "day_rate_total",
        "night_total",
        "climb_total",
        "travel_total",
        "gross_total",
        "paid_climbs",
        "onsite_hours",
        "flags",
    ])
    for s in sorted_stmts:
        writer.writerow([
            s.week_start.strftime("%Y-%m-%d"),
            s.tech_id,
            s.grade,
            s.days_worked,
            format_money(s.day_rate_total),
            format_money(s.night_total),
            format_money(s.climb_total),
            format_money(s.travel_total),
            format_money(s.gross_total),
            s.paid_climbs,
            format_hours(s.onsite_hours),
            s.flags,
        ])
    return out.getvalue()


def export_exceptions_csv(
    exceptions: List[ExceptionItem],
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
) -> str:
    """Produce exceptions.csv.

    One row per exception in date order.
    Columns: date,tech_id,visit_id,code,detail
    """
    filtered = exceptions
    if from_date or to_date:
        filtered = [
            e for e in exceptions
            if (from_date is None or e.date >= from_date)
            and (to_date is None or e.date <= to_date)
        ]

    sorted_excs = sorted(filtered, key=lambda e: (e.date, e.tech_id, e.visit_id or "", e.code))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["date", "tech_id", "visit_id", "code", "detail"])
    for e in sorted_excs:
        writer.writerow([
            e.date.strftime("%Y-%m-%d"),
            e.tech_id,
            e.visit_id,
            e.code,
            e.detail,
        ])
    return out.getvalue()


def export_errors_csv(errors: List[ErrorItem]) -> str:
    """Produce errors.csv.

    Rejected visit lines.
    Columns: line_no,visit_id,reason
    """
    sorted_errs = sorted(errors, key=lambda err: err.line_no)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["line_no", "visit_id", "reason"])
    for err in sorted_errs:
        writer.writerow([err.line_no, err.visit_id, err.reason])
    return out.getvalue()
