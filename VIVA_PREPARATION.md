# Viva Defense & Technical Reference Guide

**Capstone Project:** ECE-062 · Telecom Tower Crew Shift and Allowance Engine  
**Team ID:** E003  
**Members:** Armaan Khan (1AT24UE005) & Arpitha L (1AT24UE006)  
**Section:** ECM A  
**Evaluator:** 10 SECONDS

---

## 1. Primary Viva Question: Midnight Crossing & Night Hours Computation

> **Expected Examiner Question:**  
> *"Explain how night hours are computed for a visit that crosses midnight, and how rounding is applied."*

### The Core Concept & Mathematical Formulation:
1. **Definition of Night Window:**
   - On-site time between **22:00 (10:00 PM)** and **06:00 (6:00 AM)** earns **Rs 60.00 per whole hour**.
   - Rounding is applied **per visit** by flooring to whole hours:
     $$\text{night\_hours} = \lfloor \text{night\_minutes} / 60 \rfloor$$
     $$\text{night\_allowance} = \text{night\_hours} \times \text{Rs } 60.00$$

2. **Calendar Date Attribution:**
   - A visit crossing midnight is **not split**. It belongs strictly to the calendar date of its `check_in` (for day rate, the 2-hour threshold, travel, climbs, and weekly hours). The next calendar day gets no day rate unless it has its own visit.

3. **Interval Intersection Algorithm:**
   - Let the visit interval be $[T_{\text{in}}, T_{\text{out}}]$.
   - For every affected calendar day $d$, define the night window:
     $$W_d = [d\text{ 22:00:00},\ (d + 1)\text{ 06:00:00}]$$
   - The overlap duration in minutes is:
     $$\Delta t_d = \max\left(0, \frac{\min(T_{\text{out}}, W_{d,\text{end}}) - \max(T_{\text{in}}, W_{d,\text{start}})}{60\text{ seconds}}\right)$$
   - Total night minutes = $\sum_d \Delta t_d$.

### Concrete Examples from Official Test Pack:

#### Case 1: Midnight Crossing in Official Dataset (Line 143, VIS-0142)
- Technician: `TECH-09` | Site: `SITE-022`
- Check-in: `2026-10-15 22:40:00` | Check-out: `2026-10-16 03:10:00`
- Night window: `2026-10-15 22:00:00` to `2026-10-16 06:00:00`
- Intersection:
  $$\max(22:40, 22:00) = 22:40$$
  $$\min(03:10, 06:00) = 03:10$$
- Total duration in night window: 22:40 to 03:10 = 4 hours 30 minutes (270 minutes).
- Flooring: $270 // 60 = 4\text{ hours}$.
- Allowance: $4 \times 60 = \mathbf{\text{Rs } 240.00}$.
- Note: The remaining 30 minutes floor to 0.

#### Case 2: Night Hours Rounding (Line 32, VIS-0031)
- Technician: `TECH-05` | Site: `SITE-012`
- Check-in: `2026-10-06 21:30:00` | Check-out: `2026-10-06 23:45:00`
- Day portion: 21:30 to 22:00 (30 mins daytime).
- Night portion: 22:00 to 23:45 (105 mins night window).
- Flooring: $105 // 60 = 1\text{ whole hour}$.
- Allowance: $1 \times 60 = \mathbf{\text{Rs } 60.00}$.

---

## 2. Walkthrough of Official Planted Scenarios

| Scenario | Official Line & ID | Conditions | Engine Output |
|---|---|---|---|
| **Tower Exactly 40 m** | Line 37 (`VIS-0036`) | `TECH-06` climbs `SITE-001` (height 40 m) | Pays **Rs 300.00** (`climb_status = PAID`). |
| **Tower Exactly 60 m** | Line 42 (`VIS-0041`) | `TECH-06` climbs `SITE-002` (height 60 m) | Pays **Rs 500.00** (`climb_status = PAID`). |
| **T3 10% Bonus** | Line 45 (`VIS-0044`) | `TECH-10` (T3) climbs `SITE-004` (61 m) | Base Rs 800 + 10% = **Rs 880.00**. |
| **Cert Expiring Today** | Line 121 (`VIS-0120`) | `TECH-07` cert expires 2026-10-14, climbs on 2026-10-14 | **Valid** $\implies$ Pays **Rs 800.00** (`PAID`). |
| **Cert Expired Yesterday** | Line 136 (`VIS-0135`) | `TECH-07` climbs on 2026-10-15 | **Expired** $\implies$ Pays **Rs 0.00** (`UNCERTIFIED_CLIMB`). |
| **Sixth Climb of Week** | Line 76 (`VIS-0075`) | `TECH-04` 6th climb in week 2026-10-05 | Pays **Rs 0.00** (`EXCESS_CLIMB`). |
| **T1 Above 40 m** | Line 110 (`VIS-0109`) | `TECH-02` (T1) climbs 45 m tower | Pays **Rs 0.00** (`GRADE_VIOLATION`). |
| **Overlapping Visits** | Line 208 (`VIS-0207`) | `TECH-08` 12:00–13:30 overlaps line 204 | **Rejected** into `errors.csv`. |
| **Check-out < Check-in** | Line 209 (`VIS-0208`) | `TECH-08` 15:00 to 14:15 | **Rejected** into `errors.csv`. |
| **2-hour Day Rate Test** | Line 213 (`VIS-0212`) | 2h 00m on site (only visit) | **100% Day Rate** (Rs 1400.00). |
| **Under 2-hour Test** | Line 224 (`VIS-0223`) | 1h 59m on site (only visit) | **50% Day Rate** (Rs 700.00). |
| **5 km Travel Boundary** | Line 257 (`VIS-0256`) | `SITE-005` at exactly 5.0 km | Within 5 km $\implies$ **Rs 0.00 Travel**. |
| **Overtime Boundary (60h)** | Week 2026-10-26 | `TECH-03` works exactly 60:00 | **Not Flagged** (`flags = NONE`). |
| **Overtime Flagged (>60h)** | Week 2026-10-26 | `TECH-01` works 60:10 (60.17 hrs) | **Flagged** (`flags = OVERTIME_LIMIT`). |

---

## 3. Evaluation Artifacts Reference

The evaluator checks four exact CSV files generated in `data/`:
1. `visit_allowances.csv` — `visit_id,tech_id,site_id,work_date,onsite_minutes,night_hours,night_allowance,climb_allowance,climb_status`
2. `weekly_statement.csv` — `week_start,tech_id,grade,days_worked,day_rate_total,night_total,climb_total,travel_total,gross_total,paid_climbs,onsite_hours,flags`
3. `exceptions.csv` — `date,tech_id,visit_id,code,detail`
4. `errors.csv` — `line_no,visit_id,reason`
