"""Unit tests for business rules implementation (ECE-062)."""

import unittest
from datetime import date, datetime, timedelta

from src.models import Technician, Site, Visit
from src.rules import (
    calculate_night_minutes,
    calculate_night_allowance,
    evaluate_climb_preliminary,
    calculate_day_rate,
    calculate_travel_allowance,
)


class TestRules(unittest.TestCase):
    def test_br01_day_rate(self):
        base_rate = 850.0
        # Under 2 hours (119 minutes) -> 50%
        self.assertEqual(calculate_day_rate(base_rate, 119), 425.0)
        # Exactly 2 hours (120 minutes) -> 100%
        self.assertEqual(calculate_day_rate(base_rate, 120), 850.0)
        # Over 2 hours (150 minutes) -> 100%
        self.assertEqual(calculate_day_rate(base_rate, 150), 850.0)

    def test_br02_night_allowance_2130_to_2345(self):
        # 21:30 to 23:45 -> 105 night minutes -> 1 hour -> Rs 60
        cin = datetime(2026, 10, 6, 21, 30)
        cout = datetime(2026, 10, 6, 23, 45)
        night_min, night_hr, allowance = calculate_night_allowance(cin, cout)
        self.assertEqual(night_min, 105)
        self.assertEqual(night_hr, 1)
        self.assertEqual(allowance, 60.0)

    def test_br02_night_allowance_midnight_crossing(self):
        # 22:40 to 03:10 -> 4 h 30 min night time -> 4 hours -> Rs 240
        cin = datetime(2026, 10, 15, 22, 40)
        cout = datetime(2026, 10, 16, 3, 10)
        night_min, night_hr, allowance = calculate_night_allowance(cin, cout)
        self.assertEqual(night_min, 270)
        self.assertEqual(night_hr, 4)
        self.assertEqual(allowance, 240.0)

    def test_br03_climb_height_bands(self):
        tech_t2 = Technician("TECH-06", "Chaitra Gowda", "T2", 1100.0, date(2027, 9, 14))
        v = Visit(1, "VIS-0001", "TECH-06", "SITE-001", datetime(2026, 10, 7, 9, 0), datetime(2026, 10, 7, 11, 30), True)

        # 40m -> Rs 300
        s_40m = Site("SITE-001", "Site 1", "GBT", 40.0, 2.3)
        allowance, status, exc = evaluate_climb_preliminary(tech_t2, s_40m, v)
        self.assertIsNone(exc)
        self.assertEqual(status, "QUALIFIED")
        self.assertEqual(allowance, 300.0)

        # 60m -> Rs 500
        s_60m = Site("SITE-002", "Site 2", "GBT", 60.0, 3.3)
        allowance, status, exc = evaluate_climb_preliminary(tech_t2, s_60m, v)
        self.assertIsNone(exc)
        self.assertEqual(status, "QUALIFIED")
        self.assertEqual(allowance, 500.0)

        # 61m -> Rs 800
        s_61m = Site("SITE-004", "Site 4", "GBT", 61.0, 3.2)
        allowance, status, exc = evaluate_climb_preliminary(tech_t2, s_61m, v)
        self.assertIsNone(exc)
        self.assertEqual(status, "QUALIFIED")
        self.assertEqual(allowance, 800.0)

    def test_br03_certification_expiry_edge_cases(self):
        # Expiry on 2026-10-14
        tech = Technician("TECH-07", "Naveen", "T2", 1100.0, date(2026, 10, 14))
        s = Site("SITE-010", "Site 10", "GBT", 70.0, 14.3)

        # Climb on 2026-10-14 (Valid)
        v_valid = Visit(1, "VIS-0120", "TECH-07", "SITE-010", datetime(2026, 10, 14, 10, 0), datetime(2026, 10, 14, 13, 15), True)
        allowance, status, exc = evaluate_climb_preliminary(tech, s, v_valid)
        self.assertIsNone(exc)
        self.assertEqual(status, "QUALIFIED")
        self.assertEqual(allowance, 800.0)

        # Climb on 2026-10-15 (Expired)
        v_expired = Visit(2, "VIS-0135", "TECH-07", "SITE-016", datetime(2026, 10, 15, 9, 30), datetime(2026, 10, 15, 12, 0), True)
        allowance, status, exc = evaluate_climb_preliminary(tech, s, v_expired)
        self.assertEqual(exc, "UNCERTIFIED_CLIMB")
        self.assertEqual(status, "UNCERTIFIED_CLIMB")
        self.assertEqual(allowance, 0.0)

    def test_br04_travel_allowance(self):
        # 5.0 km earns no travel ("within 5 km")
        self.assertEqual(calculate_travel_allowance(5.0), 0.0)
        # 4.3 km earns 0.0
        self.assertEqual(calculate_travel_allowance(4.3), 0.0)
        # 23.8 km -> 23.8 * 2 * 6 = 285.60
        self.assertEqual(calculate_travel_allowance(23.8), 285.60)

    def test_br07_grade_rules(self):
        v = Visit(1, "VIS-0001", "TECH-02", "SITE-007", datetime(2026, 10, 13, 10, 0), datetime(2026, 10, 13, 12, 0), True)

        # T1 climbing 45m -> GRADE_VIOLATION
        tech_t1 = Technician("TECH-02", "Kiran Nair", "T1", 850.0, date(2027, 9, 17))
        s_45m = Site("SITE-007", "Site 7", "GBT", 45.0, 3.8)
        allowance, status, exc = evaluate_climb_preliminary(tech_t1, s_45m, v)
        self.assertEqual(exc, "GRADE_VIOLATION")
        self.assertEqual(status, "GRADE_VIOLATION")
        self.assertEqual(allowance, 0.0)

        # T3 climbing 61m -> Rs 800 + 10% = Rs 880
        tech_t3 = Technician("TECH-10", "Deepak Gowda", "T3", 1400.0, date(2027, 10, 15))
        s_61m = Site("SITE-004", "Site 4", "GBT", 61.0, 3.2)
        allowance, status, exc = evaluate_climb_preliminary(tech_t3, s_61m, v)
        self.assertIsNone(exc)
        self.assertEqual(status, "QUALIFIED")
        self.assertEqual(allowance, 880.0)


if __name__ == "__main__":
    unittest.main()
