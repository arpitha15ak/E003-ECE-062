"""Allowance computation engine for Telecom Tower Crew Shift and Allowance Engine.

Matching specifications for Team E003 (ECE-062).
"""

from __future__ import annotations
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple, Set

from src.models import (
    Technician,
    Site,
    Visit,
    VisitAllowance,
    WeeklyStatement,
    ExceptionItem,
    ErrorItem,
)
from src.rules import (
    calculate_night_allowance,
    evaluate_climb_preliminary,
    calculate_day_rate,
    calculate_travel_allowance,
    MAX_PAID_CLIMBS_PER_WEEK,
    WEEKLY_OVERTIME_LIMIT_MINUTES,
)


class AllowanceEngine:
    def __init__(
        self,
        technicians: Dict[str, Technician],
        sites: Dict[str, Site],
        accepted_visits: List[Visit],
        errors: List[ErrorItem],
        public_holidays: Optional[Set[date]] = None,
    ):
        self.technicians = technicians
        self.sites = sites
        self.accepted_visits = accepted_visits
        self.errors = errors
        self.public_holidays = public_holidays or set()

        self.visit_allowances: List[VisitAllowance] = []
        self.weekly_statements: List[WeeklyStatement] = []
        self.exceptions: List[ExceptionItem] = []
        self._computed_weeks: Set[date] = set()

    def compute_week(self, week_start: date) -> List[WeeklyStatement]:
        """Compute allowances for the Monday-Sunday week starting at week_start."""
        if week_start in self._computed_weeks:
            return [s for s in self.weekly_statements if s.week_start == week_start]

        self._computed_weeks.add(week_start)
        week_end = week_start + timedelta(days=6)

        # Filter visits in this week
        week_visits = [
            v for v in self.accepted_visits
            if week_start <= v.work_date <= week_end
        ]

        # Group by technician
        tech_visits: Dict[str, List[Visit]] = defaultdict(list)
        for v in week_visits:
            tech_visits[v.tech_id].append(v)

        statements_this_week: List[WeeklyStatement] = []

        # Sort all registered technicians by tech_id
        for tech_id in sorted(self.technicians.keys()):
            tech = self.technicians[tech_id]
            v_list = tech_visits.get(tech_id, [])

            if not v_list:
                # No visits this week -> all zeros, flags NONE
                stmt = WeeklyStatement(
                    week_start=week_start,
                    tech_id=tech_id,
                    grade=tech.grade,
                    days_worked=0,
                    day_rate_total=0.0,
                    night_total=0.0,
                    climb_total=0.0,
                    travel_total=0.0,
                    gross_total=0.0,
                    paid_climbs=0,
                    onsite_hours=0.0,
                    flags="NONE",
                )
                self.weekly_statements.append(stmt)
                statements_this_week.append(stmt)
                continue

            # Sort visits by check_in time
            v_list.sort(key=lambda v: v.check_in)

            # Process visits & climbs in chronological order
            paid_climbs_in_week = 0
            day_visits_map: Dict[date, List[VisitAllowance]] = defaultdict(list)

            for v in v_list:
                site = self.sites[v.site_id]

                # BR-02: Night allowance
                night_min, night_hr, night_pay = calculate_night_allowance(v.check_in, v.check_out)

                # BR-03 & BR-07: Climb evaluation
                base_climb_rate, preliminary_status, exc_code = evaluate_climb_preliminary(
                    tech, site, v
                )

                climb_pay = 0.0
                climb_status = preliminary_status

                if v.climbed:
                    if exc_code == "UNCERTIFIED_CLIMB":
                        climb_status = "UNCERTIFIED_CLIMB"
                        climb_pay = 0.0
                        self.exceptions.append(
                            ExceptionItem(
                                date=v.work_date,
                                tech_id=tech_id,
                                visit_id=v.visit_id,
                                code="UNCERTIFIED_CLIMB",
                                detail=f"Certification expired on {tech.climb_cert_expiry}",
                            )
                        )
                    elif exc_code == "GRADE_VIOLATION":
                        climb_status = "GRADE_VIOLATION"
                        climb_pay = 0.0
                        self.exceptions.append(
                            ExceptionItem(
                                date=v.work_date,
                                tech_id=tech_id,
                                visit_id=v.visit_id,
                                code="GRADE_VIOLATION",
                                detail=f"Grade T1 climbed {site.height_m}m tower (max 40m)",
                            )
                        )
                    else:
                        # Qualified climb candidate: check 5-climb weekly limit
                        if paid_climbs_in_week < MAX_PAID_CLIMBS_PER_WEEK:
                            paid_climbs_in_week += 1
                            climb_status = "PAID"
                            climb_pay = base_climb_rate
                        else:
                            # 6th or later climb
                            climb_status = "EXCESS_CLIMB"
                            climb_pay = 0.0
                            self.exceptions.append(
                                ExceptionItem(
                                    date=v.work_date,
                                    tech_id=tech_id,
                                    visit_id=v.visit_id,
                                    code="EXCESS_CLIMB",
                                    detail=f"Weekly paid climb limit ({MAX_PAID_CLIMBS_PER_WEEK}) exceeded",
                                )
                            )

                v_allowance = VisitAllowance(
                    visit_id=v.visit_id,
                    tech_id=tech_id,
                    site_id=v.site_id,
                    work_date=v.work_date,
                    onsite_minutes=v.onsite_minutes,
                    night_hours=night_hr,
                    night_allowance=night_pay,
                    climb_allowance=climb_pay,
                    climb_status=climb_status,
                    check_in=v.check_in,
                )
                self.visit_allowances.append(v_allowance)
                day_visits_map[v.work_date].append(v_allowance)

            # Daily allowances calculation
            day_rate_total = 0.0
            travel_total = 0.0
            total_minutes = 0

            for w_date, day_v_list in day_visits_map.items():
                day_minutes = sum(va.onsite_minutes for va in day_v_list)
                total_minutes += day_minutes

                # BR-01: Day rate
                is_holiday = w_date in self.public_holidays
                d_rate = calculate_day_rate(tech.base_day_rate, day_minutes, is_holiday)
                day_rate_total += d_rate

                # BR-04: Travel allowance for farthest site
                max_dist = max(self.sites[va.site_id].distance_km for va in day_v_list)
                t_allowance = calculate_travel_allowance(max_dist)
                travel_total += t_allowance

            night_total = sum(va.night_allowance for va in self.visit_allowances if va.tech_id == tech_id and week_start <= va.work_date <= week_end)
            climb_total = sum(va.climb_allowance for va in self.visit_allowances if va.tech_id == tech_id and week_start <= va.work_date <= week_end)

            day_rate_total = round(day_rate_total, 2)
            travel_total = round(travel_total, 2)
            night_total = round(night_total, 2)
            climb_total = round(climb_total, 2)
            gross_total = round(day_rate_total + night_total + climb_total + travel_total, 2)

            onsite_hours = round(total_minutes / 60.0, 2)

            # BR-06: Overtime limit (> 60:00 strictly)
            if total_minutes > WEEKLY_OVERTIME_LIMIT_MINUTES:
                flags = "OVERTIME_LIMIT"
                # Record overtime exception on Sunday (week_end)
                self.exceptions.append(
                    ExceptionItem(
                        date=week_end,
                        tech_id=tech_id,
                        visit_id="",
                        code="OVERTIME_LIMIT",
                        detail=f"Weekly on-site hours ({onsite_hours:.2f}) exceeded 60:00 limit",
                    )
                )
            else:
                flags = "NONE"

            stmt = WeeklyStatement(
                week_start=week_start,
                tech_id=tech_id,
                grade=tech.grade,
                days_worked=len(day_visits_map),
                day_rate_total=day_rate_total,
                night_total=night_total,
                climb_total=climb_total,
                travel_total=travel_total,
                gross_total=gross_total,
                paid_climbs=paid_climbs_in_week,
                onsite_hours=onsite_hours,
                flags=flags,
            )
            self.weekly_statements.append(stmt)
            statements_this_week.append(stmt)

        return statements_this_week
