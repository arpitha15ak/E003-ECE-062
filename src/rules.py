"""Business rules implementation for Telecom Tower Crew Shift and Allowance Engine.

Matching specifications for Team E003 (ECE-062).
Rules:
- BR-01: Day rate (under 2 hours: 50%, >= 2 hours: 100%)
- BR-02: Night allowance (22:00-06:00: Rs 60/hr floored per visit)
- BR-03: Climb allowance by height and certification
- BR-04: Travel allowance (farthest site > 5km: distance * 6 * 2)
- BR-05: Weekly limits (max 5 paid climbs/week; overtime limit > 60 hours)
- BR-07: Grade rules (T3: +10% climb allowance; T1: max 40m, >40m GRADE_VIOLATION)
- BR-08: Visit validation (no negative intervals, no overlaps)
- BR-09: Reference integrity
"""

from __future__ import annotations
from datetime import date, datetime, timedelta
from typing import Tuple, Optional
from src.models import Technician, Site, Visit


NIGHT_WINDOW_START_HOUR = 22  # 22:00
NIGHT_WINDOW_END_HOUR = 6     # 06:00
NIGHT_RATE_PER_HOUR = 60.0    # Rs 60 per whole hour

CLIMB_BASE_TIER_1_HEIGHT = 40.0   # <= 40m -> Rs 300
CLIMB_BASE_TIER_1_RATE = 300.0
CLIMB_BASE_TIER_2_HEIGHT = 60.0   # 41-60m -> Rs 500
CLIMB_BASE_TIER_2_RATE = 500.0
CLIMB_BASE_TIER_3_RATE = 800.0   # > 60m  -> Rs 800

TRAVEL_RATE_PER_KM = 6.0          # Rs 6 per km
TRAVEL_MIN_DISTANCE_KM = 5.0      # Exactly 5.0 km earns no travel ("within 5 km")

MAX_PAID_CLIMBS_PER_WEEK = 5      # Max 5 paid climbs per week
WEEKLY_OVERTIME_LIMIT_MINUTES = 3600  # Strictly > 60:00 (3600 minutes)
DAY_RATE_HALF_THRESHOLD_MINUTES = 120 # Under 2 hours (120 min) is 50%


def calculate_night_minutes(check_in: datetime, check_out: datetime) -> int:
    """BR-02: Calculate on-site minutes between 22:00 and 06:00.

    Uses interval intersection with night windows across affected dates.
    Handles midnight crossing seamlessly.
    """
    total_night_minutes = 0
    start_date = check_in.date()
    end_date = check_out.date()

    current_date = start_date - timedelta(days=1)
    last_date = end_date

    while current_date <= last_date:
        win_start = datetime.combine(current_date, datetime.min.time()) + timedelta(hours=NIGHT_WINDOW_START_HOUR)
        win_end = datetime.combine(current_date + timedelta(days=1), datetime.min.time()) + timedelta(hours=NIGHT_WINDOW_END_HOUR)

        overlap_start = max(check_in, win_start)
        overlap_end = min(check_out, win_end)

        if overlap_end > overlap_start:
            overlap_seconds = (overlap_end - overlap_start).total_seconds()
            total_night_minutes += int(overlap_seconds // 60)

        current_date += timedelta(days=1)

    return total_night_minutes


def calculate_night_allowance(check_in: datetime, check_out: datetime) -> Tuple[int, int, float]:
    """BR-02: Return (night_minutes, whole_night_hours, night_allowance)."""
    night_minutes = calculate_night_minutes(check_in, check_out)
    whole_hours = night_minutes // 60
    allowance = round(whole_hours * NIGHT_RATE_PER_HOUR, 2)
    return night_minutes, whole_hours, allowance


def evaluate_climb_preliminary(
    technician: Technician,
    site: Site,
    visit: Visit,
) -> Tuple[float, str, Optional[str]]:
    """Determine base climb allowance and status before weekly limit check.

    Returns:
        (base_allowance, preliminary_status, exception_code)
    """
    if not visit.climbed:
        return 0.0, "NOT_CLIMBED", None

    # Check certification validity
    if not technician.is_certified_on(visit.work_date):
        return 0.0, "UNCERTIFIED_CLIMB", "UNCERTIFIED_CLIMB"

    # Check grade restriction (T1 cannot climb above 40m)
    if technician.grade == "T1" and site.height_m > CLIMB_BASE_TIER_1_HEIGHT:
        return 0.0, "GRADE_VIOLATION", "GRADE_VIOLATION"

    # Base allowance by height band
    if site.height_m <= CLIMB_BASE_TIER_1_HEIGHT:
        base = CLIMB_BASE_TIER_1_RATE
    elif site.height_m <= CLIMB_BASE_TIER_2_HEIGHT:
        base = CLIMB_BASE_TIER_2_RATE
    else:
        base = CLIMB_BASE_TIER_3_RATE

    # Grade T3 receives 10% extra
    if technician.grade == "T3":
        bonus = round(base * 0.10, 2)
        allowance = round(base + bonus, 2)
    else:
        allowance = base

    return allowance, "QUALIFIED", None


def calculate_day_rate(
    base_rate: float,
    total_on_site_minutes: int,
    is_public_holiday: bool = False
) -> float:
    """BR-01: Day rate.

    - Total on-site time < 120 minutes: 50% of base rate.
    - Total on-site time >= 120 minutes: 100% of base rate.
    - Stretch Goal: If public holiday, double day rate.
    """
    if total_on_site_minutes < DAY_RATE_HALF_THRESHOLD_MINUTES:
        rate = round(base_rate * 0.5, 2)
    else:
        rate = round(base_rate * 1.0, 2)

    if is_public_holiday:
        rate = round(rate * 2.0, 2)

    return rate


def calculate_travel_allowance(max_distance_km: float) -> float:
    """BR-04: Travel allowance for the farthest valid site that day.

    - Distance <= 5.0 km earns no travel ("within 5 km").
    - Distance > 5.0 km: farthest site * 2 * Rs 6.
    """
    if max_distance_km <= TRAVEL_MIN_DISTANCE_KM:
        return 0.0
    return round(max_distance_km * 2.0 * TRAVEL_RATE_PER_KM, 2)
