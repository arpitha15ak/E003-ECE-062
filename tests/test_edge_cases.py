"""Unit tests for the official planted edge cases (ECE-062)."""

import unittest
from datetime import date, datetime
from pathlib import Path

from src.parsers import load_technicians, load_sites, load_visits
from src.engine import AllowanceEngine


class TestPlantedScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base_dir = Path(__file__).resolve().parent.parent / "data"
        cls.technicians = load_technicians(base_dir / "technicians.csv")
        cls.sites = load_sites(base_dir / "sites.csv")
        cls.accepted_visits, cls.errors = load_visits(base_dir / "visits.csv")
        cls.engine = AllowanceEngine(cls.technicians, cls.sites, cls.accepted_visits, cls.errors)

        # Compute all 4 official weeks
        cls.w1 = cls.engine.compute_week(date(2026, 10, 5))
        cls.w2 = cls.engine.compute_week(date(2026, 10, 12))
        cls.w3 = cls.engine.compute_week(date(2026, 10, 19))
        cls.w4 = cls.engine.compute_week(date(2026, 10, 26))

    def test_rejected_lines_errors(self):
        # Line 208: overlap; Line 209: checkout before checkin
        self.assertEqual(len(self.errors), 2)
        err_lines = {e.line_no: e for e in self.errors}
        self.assertIn(208, err_lines)
        self.assertEqual(err_lines[208].visit_id, "VIS-0207")
        self.assertIn("overlapping", err_lines[208].reason)

        self.assertIn(209, err_lines)
        self.assertEqual(err_lines[209].visit_id, "VIS-0208")
        self.assertIn("check-out before check-in", err_lines[209].reason)

    def test_sixth_climb_excess_climb(self):
        # TECH-04 6th climb VIS-0075 on 2026-10-10
        exc = next((e for e in self.engine.exceptions if e.visit_id == "VIS-0075"), None)
        self.assertIsNotNone(exc)
        self.assertEqual(exc.code, "EXCESS_CLIMB")
        self.assertEqual(exc.tech_id, "TECH-04")

        # In visit_allowances
        va = next((v for v in self.engine.visit_allowances if v.visit_id == "VIS-0075"), None)
        self.assertIsNotNone(va)
        self.assertEqual(va.climb_status, "EXCESS_CLIMB")
        self.assertEqual(va.climb_allowance, 0.0)

    def test_grade_violation(self):
        # TECH-02 (T1) climbing SITE-007 (45m) on VIS-0109
        exc = next((e for e in self.engine.exceptions if e.visit_id == "VIS-0109"), None)
        self.assertIsNotNone(exc)
        self.assertEqual(exc.code, "GRADE_VIOLATION")

        va = next((v for v in self.engine.visit_allowances if v.visit_id == "VIS-0109"), None)
        self.assertIsNotNone(va)
        self.assertEqual(va.climb_status, "GRADE_VIOLATION")
        self.assertEqual(va.climb_allowance, 0.0)

    def test_certification_expiry_scenarios(self):
        # VIS-0120 is on expiry date (2026-10-14) -> PAID
        va_valid = next((v for v in self.engine.visit_allowances if v.visit_id == "VIS-0120"), None)
        self.assertIsNotNone(va_valid)
        self.assertEqual(va_valid.climb_status, "PAID")
        self.assertEqual(va_valid.climb_allowance, 800.0)

        # VIS-0135 is day after expiry (2026-10-15) -> UNCERTIFIED_CLIMB
        va_exp = next((v for v in self.engine.visit_allowances if v.visit_id == "VIS-0135"), None)
        self.assertIsNotNone(va_exp)
        self.assertEqual(va_exp.climb_status, "UNCERTIFIED_CLIMB")
        self.assertEqual(va_exp.climb_allowance, 0.0)

    def test_overtime_limit_boundary(self):
        # In week 2026-10-26:
        # TECH-03 works exactly 60.00 hours -> flags NONE
        stmt_t3 = next((s for s in self.w4 if s.tech_id == "TECH-03"), None)
        self.assertIsNotNone(stmt_t3)
        self.assertEqual(stmt_t3.onsite_hours, 60.00)
        self.assertEqual(stmt_t3.flags, "NONE")

        # TECH-01 works 60:10 (60.17 hours) -> flags OVERTIME_LIMIT
        stmt_t1 = next((s for s in self.w4 if s.tech_id == "TECH-01"), None)
        self.assertIsNotNone(stmt_t1)
        self.assertEqual(stmt_t1.onsite_hours, 60.17)
        self.assertEqual(stmt_t1.flags, "OVERTIME_LIMIT")


if __name__ == "__main__":
    unittest.main()
