# E003-ECE-062: Telecom Tower Crew Shift and Allowance Engine

**Capstone Project — 10 SECONDS**  
**Team ID:** E003  
**Members:**  
- Armaan Khan (1AT24UE005, `ak0333340@gmail.com`)  
- Arpitha L (1AT24UE006, `arpithagowdaarpitha48@gmail.com`)  
**Section:** ECM A  
**Course Code:** ECE-062  
**Domain:** Service Operations — Telecom Field Maintenance  
**Runtime:** Python 3.10+ (Standard Library Only)
      Video link:https://drive.google.com/file/d/1BUDly_oL3GY3Gl2xJMl0LaHfvQC_RVWc/view?usp=drivesdk 

---

## 1. Project Overview

This project is a high-precision, command-file driven payroll support engine developed for telecom tower maintenance contractors. The engine ingests technician registrations, site configurations, and raw field visit logs to calculate accurate daily and weekly allowances, enforce industry compliance rules, and output formatted weekly statements alongside an audit-ready compliance exceptions report.

### Core Capabilities
- **Day Rate Evaluation (BR-01):** Paid once per calendar day with at least one accepted visit (50% if under 2 hours, 100% if $\ge$ 2 hours).
- **Night Allowance (BR-02):** Rs 60/hr for work between 22:00 and 06:00, floored to whole hours per visit. Handles midnight-crossing shifts.
- **Climb Allowance & Grade Enforcement (BR-03 & BR-07):** Height band pricing ($\le 40$m: Rs 300, 41–60m: Rs 500, $>60$m: Rs 800), T3 10% bonus, and T1 height restriction ($\le 40$m only).
- **Travel Return Allowance (BR-04):** Rs 6/km each way (Rs 12/km round trip) for the farthest site visited (>5 km only; $\le 5.0$ km earns Rs 0).
- **Weekly Constraints (BR-05 & BR-06):** Max 5 paid climbs per Monday–Sunday week (6th+ flagged `EXCESS_CLIMB`); overtime compliance flag for weekly hours $> 60:00$ (`OVERTIME_LIMIT`).
- **Robust Validation (BR-08 & BR-09):** Rejection of check-out before check-in and overlapping visits for the same technician into `errors.csv`.

---

## 2. Directory Structure

```
E003-ECE-062/
├── README.md                   # Complete documentation & usage guide
├── DESIGN.md                   # Architecture & domain model specification
├── DECISION_LOG.md             # Architectural and rule decision log
├── VIVA_PREPARATION.md         # Detailed viva answers & midnight crossing math
├── main.py                     # Primary executable entry point
├── src/
│   ├── __init__.py
│   ├── models.py               # Domain dataclasses (Technician, Site, Visit, Statements)
│   ├── rules.py                # Pure business rule implementations (BR-01..BR-07)
│   ├── parsers.py              # CSV/file loaders and row validators
│   ├── engine.py               # AllowanceEngine scheduling and aggregation
│   ├── reports.py              # Official evaluation CSV generators
│   └── cli.py                  # Command-file processor (commands.txt driver)
├── data/
│   ├── technicians.csv         # 12 field technicians (T1, T2, T3)
│   ├── sites.csv               # 30 telecom sites (GBT & RTT, 25m–80m)
│   ├── visits.csv              # 349 field visits over 4 weeks
│   ├── commands.txt            # Official command file
│   ├── README.md               # Official sample pack notes
│   ├── visit_allowances.csv    # Generated evaluation output 1
│   ├── weekly_statement.csv    # Generated evaluation output 2
│   ├── exceptions.csv          # Generated evaluation output 3
│   └── errors.csv              # Generated evaluation output 4
└── tests/
    ├── __init__.py
    ├── test_rules.py           # Unit tests for individual rules
    ├── test_parsers.py         # Unit tests for file parsing
    └── test_edge_cases.py      # Unit tests for all official planted scenarios
```

---

## 3. Quick Start & Execution

### Prerequisites
- Python 3.10 or higher.
- Zero external pip dependencies (runs entirely on Python standard library).

### Running with Official Command File
Execute the engine using `data/commands.txt`:
```bash
python main.py data/commands.txt
```
Or simply run without arguments (defaults to `data/commands.txt`):
```bash
python main.py
```

### Generated Evaluation CSV Files
The engine executes all commands in `commands.txt` and automatically generates the 4 required evaluation artifacts in `data/`:
1. **`visit_allowances.csv`**: One row per accepted visit, sorted by `tech_id` then `check_in`.
2. **`weekly_statement.csv`**: One row per technician per week (all 12 technicians across all computed weeks), sorted by `week_start` then `tech_id`.
3. **`exceptions.csv`**: One row per exception in date order (`EXCESS_CLIMB`, `GRADE_VIOLATION`, `UNCERTIFIED_CLIMB`, `OVERTIME_LIMIT`).
4. **`errors.csv`**: Rejected visit lines (`line_no,visit_id,reason`).

---

## 4. Running Unit Tests

Run the full automated test suite: 
```bash
python -m unittest discover tests
```

Expected output:
```
............
----------------------------------------------------------------------
Ran 12 tests in 0.020s

OK
## Project Demo Video

[Watch our 5-minute project demonstration] https://drive.google.com/file/d/1BUDly_oL3GY3Gl2xJMl0LaHfvQC_RVWc/view?usp=drivesdk
---

## 5. Summary of Verified Planted Scenarios

1. **Visit from 21:30 to 23:45 (Night Hours Rounding):** `VIS-0031` isolates 105 night minutes between 22:00 and 23:45 $\implies 1\text{ hour} \implies \text{Rs } 60.00$.
2. **Tower of Exactly 40 m & 60 m:** `VIS-0036` (40 m) pays Rs 300.00; `VIS-0041` (60 m) pays Rs 500.00.
3. **T3 Uplift:** `VIS-0044` (T3 on 61 m) pays base Rs 800 + 10% = Rs 880.00.
4. **Certification Expiring on Visit Date:** `VIS-0120` (2026-10-14) is valid and paid; `VIS-0135` (2026-10-15) is logged as `UNCERTIFIED_CLIMB`.
5. **Sixth Climb of the Week:** `VIS-0075` (`TECH-04` on 2026-10-10) is flagged as `EXCESS_CLIMB` and earns Rs 0.00.
6. **Visit Crossing Midnight:** `VIS-0142` (22:40 to 03:10 next day) yields 4 night hours (Rs 240.00) and belongs to the check-in calendar day.
7. **T1 Above 40 m:** `VIS-0109` (`TECH-02` climbing 45 m) logged as `GRADE_VIOLATION`.
8. **Overlapping Visits & Checkout < Checkin:** Line 208 (`VIS-0207`) and Line 209 (`VIS-0208`) rejected into `errors.csv`.
9. **Weekly Overtime Boundary (60h):** `TECH-03` works exactly 60:00 (flags `NONE`); `TECH-01` works 60:10 (flags `OVERTIME_LIMIT`).
    

---

## 6. Viva Guide

For detailed mathematical proofs, viva answers, and midnight-crossing explanation, refer to [VIVA_PREPARATION.md](VIVA_PREPARATION.md).
