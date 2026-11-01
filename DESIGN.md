# E003-ECE-062 Design Document

## Project Design

**Telecom Tower Crew Shift and Allowance Engine**  
Team: E003  
Members: Armaan Khan and Arpitha L  
Language: Python 3.10+

## 1. Design Objective

Our command-file driven application calculates daily and weekly allowances for telecom tower maintenance technicians. It reads technician, site, and visit data from input files, validates the visits, applies the business rules, and prints weekly allowance statements and a compliance exceptions list.

There is no user interface. We have chosen Python 3.10+ and a simple standard-library implementation so that the solution remains readable, testable, and easy for both team members to explain and modify during the viva.

## 2. Scope and Design Assumptions

- Money is represented as integer rupees wherever possible. T3's 10% climb bonus is calculated exactly and rounded to the nearest rupee using a documented rule: `round(value)` with Python's normal half-to-even behavior is avoided; the implementation will use `(value + 5) // 10` for positive values.
- Dates use `YYYY-MM-DD`; times use 24-hour `HH:MM`.
- A visit's date is its check-in calendar date. A visit may cross midnight, but it remains part of that visit date for daily and weekly grouping.
- A certification is valid when `visit_date <= expiry_date`, so expiry on the visit date is valid.
- A week starts on Monday and ends on Sunday. The week key is the Monday date.
- Visit duration is measured in minutes. Weekly hours are calculated from total accepted on-site minutes and displayed to two decimal places when needed.
- Blank lines and the header row in input files are ignored. Malformed rows are reported as input errors and do not stop processing of other rows.
- The exact command-line syntax and output labels will be finalized after the sample files and visible expected outputs are received.

## 3. Domain Model

### Technician

Fields: `technician_id`, `name`, `grade`, `base_day_rate`, `certification_expiry_date`.

Allowed grades are `T1`, `T2`, and `T3`.

### Site

Fields: `site_id`, `tower_type`, `height_m`, `distance_km`.

Allowed tower types are `GBT` and `RTT`.

### Visit

Fields: `line_number`, `technician_id`, `site_id`, `visit_date`, `check_in`, `check_out`, `climbed`.

The visit stores combined date-time values internally so that duration, midnight crossing, and overlap checks are unambiguous.

### VisitResult

Stores the accepted visit's calculated values: duration minutes, night minutes, night hours, climb allowance, travel allowance contribution, validation status, and exception codes.

### DailySummary

Stores one technician's totals for one calendar date: accepted visits, total on-site minutes, day allowance, night allowance, climb allowance, travel allowance, and daily total.

### WeeklySummary

Stores one technician's totals for one Monday-Sunday week, plus paid climb count, total on-site hours, and all exceptions belonging to that technician and week.

## 4. Business Rules

All rules are named so that they can be referenced in code comments, tests, the decision log, and the viva.

### BR-01: Day rate

Pay one day allowance for each calendar date with at least one accepted visit for the technician. If total accepted on-site time for that date is under 2 hours (less than 120 minutes), pay 50% of the base day rate. Otherwise pay 100%.

### BR-02: Night allowance

For each accepted visit, count the minutes that fall in the night window 22:00 through 06:00. Convert that visit's night minutes to whole hours by flooring: `night_minutes // 60`. Pay `whole_night_hours * Rs 60`. Rounding is performed separately for each visit, not after adding visits together.

For a visit crossing midnight, split the time interval at midnight and intersect it with the night window on each affected date. Example: 21:30-23:45 has 105 night minutes, therefore 1 night hour and Rs 60.

### BR-03: Climb allowance by height and certification

Only a visit with `climbed = true` can receive climb allowance. Height bands are inclusive as follows:

| Height | Base allowance |
|---|---:|
| 0-40 m | Rs 300 |
| 41-60 m | Rs 500 |
| Above 60 m | Rs 800 |

The technician must be certified on the visit date. Since the expiry date is inclusive, certification expiring on the visit date is valid. An invalid certification produces `UNCERTIFIED_CLIMB` and zero climb allowance.

### BR-04: Travel allowance

For each technician and calendar date, find the farthest site visited that day by `distance_km`. If the farthest site is more than 5 km away, pay `distance_km * Rs 6 * 2` for the return journey. Travel is calculated once per day and is not summed across sites. A distance of exactly 5 km earns nothing.

### BR-05: Weekly paid-climb limit

For each technician and Monday-Sunday week, at most five otherwise-valid climbs are paid. The first five qualifying climbs are paid. Each later qualifying climb receives zero climb allowance and the exception `CLIMB_LIMIT_EXCEEDED`.

### BR-06: Weekly overtime limit

For each technician and Monday-Sunday week, total accepted on-site hours above 60 are flagged with `OVERTIME_LIMIT`. The hours are still included in the statement; this rule flags the compliance issue and does not remove the related day, night, travel, or climb payment.

### BR-07: Grade rules

- T3 receives a 10% increase on a paid climb allowance.
- T1 may not climb a tower above 40 m. The visit receives `GRADE_VIOLATION` and zero climb allowance.
- T2 has no additional grade restriction.

Grade validation is applied before counting a climb toward the weekly paid-climb limit. A climb that is uncertified or grade-invalid is not a paid climb and does not consume one of the five paid-climb slots.

### BR-08: Visit validation and rejection

Reject a visit when check-out is before check-in, or when it overlaps an already accepted visit for the same technician. If two valid rows overlap, the later input line is rejected. A rejected row contributes no allowance, no daily hours, and no weekly climb count. The rejection is printed in the error/exception output with its input line number.

### BR-09: Visit identity and references

Technician and site IDs must exist in their registration files. Unknown references, invalid grade/tower type, invalid date/time, negative numeric values, and missing required fields are input errors. Invalid rows are not accepted for calculation.

## 5. Processing Design

Our processing sequence is:

1. Read and validate technician registrations.
2. Read and validate site registrations.
3. Read visit rows in input order.
4. Validate each row's fields and references.
5. Build a combined check-in/check-out interval. For a check-out time earlier than check-in on the same stated date, treat it as a next-day check-out; this supports midnight crossing. A separate date-time value that is earlier than check-in is rejected.
6. Check overlap against already accepted visits for that technician. Reject the later row if intervals intersect.
7. Calculate per-visit duration, night minutes/hours, and preliminary climb result.
8. Group accepted visits by technician/date and calculate day rate and travel.
9. Group daily results by technician/Monday-Sunday week and enforce the five-climb and 60-hour limits.
10. Print one deterministic weekly statement per technician and a deterministic exceptions list.

The implementation will use small functions and data classes with one clear responsibility per area: input handling, time calculation, validation, allowance calculation, and reporting. This keeps the design simple without introducing unnecessary frameworks or advanced patterns.

## 6. Input and Output Design

The initial input format will be CSV because it is simple to inspect and easy to create from sample data. Proposed files:
The reporter will sort technicians by technician ID, days by date, and exceptions by week, technician, visit date, and input line number. This makes output reproducible and suitable for exact comparison. Before coding, the output labels and currency formatting will be aligned with the supplied expected-output files.

Each weekly statement will contain the technician, week start/end, one row per worked date, daily components, and a weekly total. The exceptions section will include exception code, technician, date, site, input line, and a short reason. Rejected input rows will also be visible so that validation behavior can be demonstrated.

## 7. Calculation Decisions

- Night calculation uses interval intersection, not just the clock values. This handles visits crossing midnight and visits longer than one day without special-case arithmetic.
- The 2-hour day-rate threshold uses total accepted visit minutes for the date and is strict: 119 minutes is half rate; 120 minutes is full rate.
- Travel uses the maximum distance among accepted visits on that date. A rejected visit is not considered.
- A climb must pass certification and grade checks before it can consume a weekly paid-climb slot.
- The first five qualifying climbs are paid in accepted input order within the week. The sixth and later qualifying climbs are flagged and unpaid.
- A visit can earn night allowance even when its climb allowance is zero, unless the entire visit is rejected.
- Overlap uses half-open intervals `[check_in, check_out)`, so a visit ending exactly when another begins is not overlapping.

## 8. Items to Confirm Against the Supplied Evaluation Files

1. Exact file names, header spelling, and whether boolean `climbed` is `Y/N`, `true/false`, or `1/0`.
2. Exact weekly statement layout and whether fractional rupees are printed with two decimal places.
3. Whether a same-date check-out earlier than check-in is always intended to mean next-day checkout; the current design assumes yes because midnight crossing is required.
4. Whether rejected rows appear in the same exceptions file or in a separate validation-errors section.
5. Whether the hidden evaluator expects all technicians, including technicians with no visits in the selected week, to be printed.

We will compare these points with the sample files and visible expected outputs when they are provided. Any change will be recorded in `DECISION_LOG.md` with the reason and the affected business rule.


