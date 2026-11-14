# ECE-062 – Telecom Tower Crew Shift and Allowance Engine — Sample Data Pack
Prepared by 10 SECONDS for Team E003.

This pack is the input for a tower-maintenance contractor's crew allowance engine: 12 technicians, 30 sites and four weeks of visit logs (Mon 2026-10-05 to Sun 2026-11-01).

Pack conventions where the brief is silent: a visit belongs to the calendar date of its check_in (day rate, the under-2-hours test, travel, climbs and weekly hours); a visit crossing midnight is not split. Night hours = minutes of the visit falling in 22:00–06:00, divided by 60 and rounded down, per visit. Certification is valid up to and including `climb_cert_expiry`. Only paid climbs count towards the 5 per week; climbs are counted in check_in order. A site at exactly 5.0 km earns no travel ("within 5 km"). Travel = farthest valid site that day × 2 × Rs 6. Weekly on-site hours above 60:00 (strictly more) are flagged. Validation is done per technician in file-line order; a rejected line is ignored for every allowance.

## Files
| File | What it holds | Rows |
|---|---|---|
| technicians.csv | Field technicians with grade, day rate and climb certification | 12 |
| sites.csv | Tower sites with height and distance from depot | 30 |
| visits.csv | Visit logs over 4 weeks | 349 |
| commands.txt | Load, weekly compute and print commands | 12 |

## Column reference
Conventions: dates `YYYY-MM-DD`; timestamps `YYYY-MM-DD HH:MM:SS` (24h, IST, no timezone suffix); money in Rs as plain decimals (no commas, no symbol); percentages as plain numbers (12.5 = 12.5%); booleans `true`/`false`; IDs uppercase with a fixed prefix.

### technicians.csv
| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| tech_id | string | TECH-nn | TECH-01 … TECH-12 | Primary key |
| tech_name | string | - |  |  |
| grade | string | - | T1, T2, T3 | T1: no climbs above 40 m; T3: +10% climb allowance |
| base_day_rate | decimal | Rs |  | Paid once per calendar day with a visit |
| climb_cert_expiry | date | YYYY-MM-DD |  | Valid on and before this date |
| mobile | string | 10 digits | starts 6–9 |  |

### sites.csv
| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| site_id | string | SITE-nnn | SITE-001 … SITE-030 | Primary key |
| site_name | string | - |  |  |
| tower_type | string | - | GBT, RTT | Not used by any rule |
| height_m | integer | metres | 25–80 | ≤ 40 Rs 300; 41–60 Rs 500; > 60 Rs 800 |
| distance_km | decimal | km, 1 decimal |  | One-way distance from the depot |
| city | string | - |  |  |

### visits.csv
| Column | Type | Units / format | Allowed values | Notes |
|---|---|---|---|---|
| visit_id | string | VIS-nnnn | unique | Numbered in file order |
| tech_id | string | TECH-nn | must exist |  |
| site_id | string | SITE-nnn | must exist |  |
| check_in | timestamp | YYYY-MM-DD HH:MM:SS |  |  |
| check_out | timestamp | YYYY-MM-DD HH:MM:SS |  | May be on the next day (midnight crossing) |
| climbed | boolean | true/false |  |  |

## Command file format
`commands.txt` holds one command per line as `COMMAND_NAME|arg1|arg2|...`. Commands must be processed in file order, top to bottom. Lines starting with `#` are comments and blank lines are ignored.

| Command | Arguments (in order) | Meaning |
|---|---|---|
| LOAD_TECHNICIANS | file |  |
| LOAD_SITES | file |  |
| LOAD_VISITS | file | Validate (check-out before check-in, overlap) and store |
| COMPUTE_WEEK | week_start (Monday) | Compute visit, day and week allowances for Mon–Sun |
| PRINT_STATEMENT | week_start | Write the weekly statement rows for every technician |
| PRINT_EXCEPTIONS | from_date \| to_date | Write the exceptions list |

`climb_status` is PAID, NOT_CLIMBED, UNCERTIFIED_CLIMB, GRADE_VIOLATION or EXCESS_CLIMB. Exception codes: UNCERTIFIED_CLIMB, GRADE_VIOLATION, EXCESS_CLIMB, OVERTIME_LIMIT. `onsite_hours` with 2 decimals; `flags` is `;`-separated codes or `NONE`; money with 2 decimals.

## Planted scenarios
Line numbers count the header row as line 1, so the first data row of a CSV is line 2. For commands.txt the line number is the physical line in the file (comment lines included).

- **Visit from 21:30 to 23:45 (night hours rounding)** — visits.csv line 32 (VIS-0031, TECH-05 SITE-012 2026-10-06 21:30:00 → 2026-10-06 23:45:00): 21:30–23:45 is on site 1 h 45 min after 22:00 → 1 whole night hour → Rs 60.
- **Tower of exactly 40 m and exactly 60 m** — visits.csv line 37 (VIS-0036, TECH-06 SITE-001 2026-10-07 09:00:00 → 2026-10-07 11:30:00) climbs a 40 m tower → Rs 300 (up to 40 m); visits.csv line 42 (VIS-0041, TECH-06 SITE-002 2026-10-07 12:30:00 → 2026-10-07 15:00:00) climbs a 60 m tower → Rs 500 (41–60 m). TECH-06 is T2, so no uplift.
- **Certification expiring on the visit date** — TECH-07 certification expires 2026-10-14. visits.csv line 121 (VIS-0120, TECH-07 SITE-010 2026-10-14 10:00:00 → 2026-10-14 13:15:00) climbs ON the expiry date → valid → allowance paid. visits.csv line 136 (VIS-0135, TECH-07 SITE-016 2026-10-15 09:30:00 → 2026-10-15 12:00:00) climbs the next day → UNCERTIFIED_CLIMB, no allowance.
- **Sixth climb of the week** — TECH-04 climbs once every day Mon–Sat of week 2026-10-05: visits.csv lines 4, 21, 39, 50, 62, 76. The sixth climb (VIS-0075, line 76) earns no allowance and is flagged EXCESS_CLIMB.
- **Visit crossing midnight** — visits.csv line 143 (VIS-0142, TECH-09 SITE-022 2026-10-15 22:40:00 → 2026-10-16 03:10:00) crosses midnight: night time is 22:40–03:10 = 4 h 30 min → 4 night hours → Rs 240; the visit (and its climb and travel) belongs to the check-in date, so the next calendar day gets no day rate unless it has its own visit.

Extra traps (realistic things your validation should catch):

- **T1 above 40 m** — visits.csv line 110 (VIS-0109, TECH-02 SITE-007 2026-10-13 10:00:00 → 2026-10-13 12:00:00): TECH-02 is T1 and climbs a 45 m tower → GRADE_VIOLATION, no climb allowance (day rate and travel still paid).
- **T3 uplift** — visits.csv line 45 (VIS-0044, TECH-10 SITE-004 2026-10-08 08:30:00 → 2026-10-08 11:00:00): TECH-10 (T3) climbs 61 m → Rs 800 + 10% = Rs 880.
- **Overlapping visits** — visits.csv line 208 (VIS-0207, TECH-08 SITE-013 2026-10-20 12:00:00 → 2026-10-20 13:30:00) starts at 12:00 while VIS-0203 (line 204) runs to 12:30 → reject the LATER log line VIS-0207 with an error.
- **Check-out before check-in** — visits.csv line 209 (VIS-0208, TECH-08 SITE-017 2026-10-20 15:00:00 → 2026-10-20 14:15:00) → rejected with an error.
- **2-hour day boundary** — visits.csv line 213 (VIS-0212, TECH-11 SITE-018 2026-10-21 09:00:00 → 2026-10-21 11:00:00) is exactly 2 h 00 min (only visit that day) → full day rate; visits.csv line 224 (VIS-0223, TECH-11 SITE-021 2026-10-22 09:00:00 → 2026-10-22 10:59:00) is 1 h 59 min → 50% of the day rate.
- **Travel: farthest site only, 5 km threshold** — visits.csv line 237 (VIS-0236, TECH-12 SITE-015 2026-10-23 09:00:00 → 2026-10-23 11:00:00) (32.1 km) and visits.csv line 246 (VIS-0245, TECH-12 SITE-019 2026-10-23 12:00:00 → 2026-10-23 14:30:00) (63.4 km) on the same day → travel = 2 × 63.4 × 6 only. visits.csv line 257 (VIS-0256, TECH-12 SITE-005 2026-10-24 09:30:00 → 2026-10-24 12:00:00) is to SITE-005 at exactly 5.0 km → within 5 km → no travel.
- **Weekly hours boundary** — TECH-03 works 6 × 10 h = exactly 60:00 in week 2026-10-26 (last visit visits.csv line 334 (VIS-0333, TECH-03 SITE-006 2026-10-31 07:00:00 → 2026-10-31 12:00:00)) → NOT flagged; TECH-01 works 60:10 the same week → OVERTIME_LIMIT.
- **Out-of-order log line** — visits.csv line 221 has an earlier check_in than line 220; group by technician and sort by check_in before computing.

## What is NOT in this pack
Expected outputs are not provided for this set. Validate your engine with your own test suite against the rules in your brief (BR-01 … BR-07). A separate hidden input set with the same schema will be used at final evaluation; outputs are compared field-for-field, so follow the column formats above exactly in your own output.

## Output format expected at evaluation
Produce these files (CSV, header row, same conventions as above). Column order matters.

### visit_allowances.csv
One row per accepted visit, sorted by tech_id then check_in.

Columns in order: `visit_id`, `tech_id`, `site_id`, `work_date`, `onsite_minutes`, `night_hours`, `night_allowance`, `climb_allowance`, `climb_status`

### weekly_statement.csv
One row per technician per week (also for weeks with no visits, all zero), sorted by week_start then tech_id.

Columns in order: `week_start`, `tech_id`, `grade`, `days_worked`, `day_rate_total`, `night_total`, `climb_total`, `travel_total`, `gross_total`, `paid_climbs`, `onsite_hours`, `flags`

### exceptions.csv
One row per exception in date order.

Columns in order: `date`, `tech_id`, `visit_id`, `code`, `detail`

### errors.csv
Rejected visit lines.

Columns in order: `line_no`, `visit_id`, `reason`
