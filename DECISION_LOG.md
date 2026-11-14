# DECISION LOG

**Project:** ECE-062 · Telecom Tower Crew Shift and Allowance Engine  
**Team ID:** E003  
**Members:** Armaan Khan (1AT24UE005) & Arpitha L (1AT24UE006)  
**Section:** ECM A  
**Language:** Python 3.10+ (Standard Library)

---

## Decision Record Index

| ID | Date | Area | Decision Summary | Status |
|---|---|---|---|---|
| **DL-01** | 2026-11-02 | Time Arithmetic | Midnight crossing handling via date combination | Adopted |
| **DL-02** | 2026-11-03 | Interval Overlap | Half-open intervals `[start, end)` for visit overlap validation | Adopted |
| **DL-03** | 2026-11-04 | Night Allowance | Interval intersection with `[22:00, 06:00]` night windows across affected dates | Adopted |
| **DL-04** | 2026-11-05 | Climb Allowance | Rounding of T3 10% bonus and height boundary definitions | Adopted |
| **DL-05** | 2026-11-06 | Travel Calculation | Single maximum return distance per day; threshold strictly `> 5 km` | Adopted |
| **DL-06** | 2026-11-07 | Exception Priority | Order of evaluation: Data integrity -> Certification -> Grade -> Weekly limit | Adopted |
| **DL-07** | 2026-11-08 | CLI & Input Drivers | Dual support: direct CLI flags and command files | Adopted |
| **DL-08** | 2026-11-09 | Stretch Goals | Public holiday double day rate and SLA site visit audit report | Implemented |

---

## Detailed Records

### DL-01: Midnight Crossing Handling
- **Context:** Technicians regularly work shifts that start in the late evening and conclude the following morning (e.g., 22:30 to 02:30).
- **Decision:** If `check_out_time < check_in_time`, the check-out is recognized as occurring on `visit_date + 1 day`. Both timestamps are combined into `datetime` objects (`start_dt` and `end_dt`) anchored to the visit date.
- **Affected Rules:** BR-02, BR-08.
- **Rationale:** Keeps visit grouping linked to the check-in calendar day while maintaining unambiguous duration and overlap mathematics.

### DL-02: Overlap Rule Semantics
- **Context:** Two visits on the same day may occur back-to-back (e.g., visit 1: 10:00–12:00; visit 2: 12:00–14:00).
- **Decision:** Use half-open intervals `[start, end)`. Two intervals overlap if and only if `max(start1, start2) < min(end1, end2)`. When an overlap occurs, the later line in the input file is rejected with `OVERLAPPING_VISIT`.
- **Affected Rules:** BR-08.
- **Rationale:** Back-to-back site visits (where departure from one coincides with arrival at the next) are standard in telecom field work and should not be falsely rejected.

### DL-03: Night Window Calculation
- **Context:** BR-02 stipulates Rs 60/hr for on-site time between 22:00 and 06:00, counted in whole hours rounded down per visit. Edge case: 21:30 to 23:45.
- **Decision:** Each visit interval `[start_dt, end_dt]` is intersected with candidate night windows `[day_i 22:00, day_{i+1} 06:00]`. Overlap minutes are summed across windows and integer divided by 60 (`minutes // 60`).
- **Validation:** 21:30–23:45 produces exactly 105 night minutes, flooring to 1 hour = Rs 60.00. 23:00–03:00 produces 240 minutes, flooring to 4 hours = Rs 240.00.
- **Affected Rules:** BR-02.

### DL-04: Height Bands and Climb Allowance Rounding
- **Context:** BR-03 specifies bands up to 40m (Rs 300), 41–60m (Rs 500), and above 60m (Rs 800). T3 receives 10% extra.
- **Decision:**
  - Up to 40.0m: Rs 300 (40.0m is Rs 300).
  - 40.1m to 60.0m: Rs 500 (60.0m is Rs 500).
  - Above 60.0m: Rs 800.
  - T3 10% bonus: Base rates are 300 (+30 = 330), 500 (+50 = 550), and 800 (+80 = 880). Integer formula `(base * 10 + 5) // 100` is used to prevent float rounding issues.
- **Affected Rules:** BR-03, BR-07.

### DL-05: Travel Allowance Calculation
- **Context:** BR-04 stipulates Rs 6 per km each way for the farthest site visited that day; sites within 5 km earn nothing.
- **Decision:** Return trip multiplier is `2 * 6 = 12`. Threshold is strictly greater than 5.0 km (`max_distance > 5.0`). Exactly 5.0 km returns Rs 0.00.
- **Affected Rules:** BR-04.

### DL-06: Climb Qualification and Weekly Limit Priority
- **Context:** At most 5 paid climbs per technician per Monday–Sunday week. What happens if an earlier climb has a grade violation or expired certification?
- **Decision:** A climb must be otherwise valid (certified technician and grade compliant) before it can consume one of the 5 paid climb slots. Uncertified climbs and grade violations receive Rs 0 climb allowance and are logged with their respective exception codes (`UNCERTIFIED_CLIMB`, `GRADE_VIOLATION`), but they do NOT consume a weekly paid climb slot.
- **Affected Rules:** BR-03, BR-05, BR-07.

### DL-07: Standard Library Only Execution
- **Context:** The engine must be portable, reliable, and easily explainable in the viva without third-party framework dependencies.
- **Decision:** Zero external pip dependencies; uses standard library modules (`csv`, `datetime`, `dataclasses`, `argparse`, `unittest`, `io`, `pathlib`).
- **Rationale:** Ensures execution across any compliant Python 3.10+ runtime without installation friction or version conflicts.
