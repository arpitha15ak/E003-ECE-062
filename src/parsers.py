"""Input parsers and validation for Telecom Tower Crew Shift and Allowance Engine.

Matching official schemas from 10 SECONDS evaluation specification.
"""

from __future__ import annotations
import csv
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict

from src.models import Technician, Site, Visit, ErrorItem


def parse_date(value: str) -> date:
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def parse_timestamp(value: str) -> datetime:
    # 24h, IST: YYYY-MM-DD HH:MM:SS
    return datetime.strptime(value.strip(), "%Y-%m-%d %H:%M:%S")


def parse_bool(value: str) -> bool:
    v = value.strip().lower()
    if v in ("true", "t", "yes", "y", "1"):
        return True
    if v in ("false", "f", "no", "n", "0"):
        return False
    raise ValueError(f"Cannot parse boolean from '{value}'")


def load_technicians(file_path: str | Path) -> Dict[str, Technician]:
    """Load technicians from technicians.csv."""
    technicians: Dict[str, Technician] = {}
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Technicians file not found: {file_path}")

    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            tech_id = row["tech_id"].strip()
            name = row["tech_name"].strip()
            grade = row["grade"].strip().upper()
            day_rate = float(row["base_day_rate"].strip())
            expiry = parse_date(row["climb_cert_expiry"])
            mobile = row.get("mobile", "").strip()

            technicians[tech_id] = Technician(
                tech_id=tech_id,
                tech_name=name,
                grade=grade,
                base_day_rate=day_rate,
                climb_cert_expiry=expiry,
                mobile=mobile,
            )

    return technicians


def load_sites(file_path: str | Path) -> Dict[str, Site]:
    """Load sites from sites.csv."""
    sites: Dict[str, Site] = {}
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Sites file not found: {file_path}")

    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            site_id = row["site_id"].strip()
            site_name = row.get("site_name", "").strip()
            tower_type = row["tower_type"].strip().upper()
            height_m = float(row["height_m"].strip())
            distance_km = float(row["distance_km"].strip())
            city = row.get("city", "").strip()

            sites[site_id] = Site(
                site_id=site_id,
                site_name=site_name,
                tower_type=tower_type,
                height_m=height_m,
                distance_km=distance_km,
                city=city,
            )

    return sites


def load_visits(
    file_path: str | Path,
) -> Tuple[List[Visit], List[ErrorItem]]:
    """Ingest and validate visits from visits.csv.

    Validation rules:
    - Check-out before check-in -> reject with error.
    - Two visits by the same technician overlapping in time -> reject later log line with error.
    - Preserves 1-based line number (header is line 1).
    """
    accepted_visits: List[Visit] = []
    errors: List[ErrorItem] = []
    tech_accepted_visits: Dict[str, List[Visit]] = defaultdict(list)

    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Visits file not found: {file_path}")

    with open(path, "r", encoding="utf-8-sig") as f:
        # Read lines directly to keep exact line numbers
        reader = csv.reader(f)
        header = next(reader, None)

        for line_no, row in enumerate(reader, start=2):
            if not row or all(c.strip() == "" for c in row):
                continue

            visit_id = row[0].strip()
            tech_id = row[1].strip()
            site_id = row[2].strip()
            cin_str = row[3].strip()
            cout_str = row[4].strip()
            climbed_str = row[5].strip()

            try:
                cin = parse_timestamp(cin_str)
                cout = parse_timestamp(cout_str)
                climbed = parse_bool(climbed_str)
            except Exception as e:
                errors.append(ErrorItem(line_no, visit_id, f"Invalid format: {e}"))
                continue

            # Check-out before or equal to check-in
            if cout <= cin:
                errors.append(ErrorItem(line_no, visit_id, "check-out before check-in"))
                continue

            candidate = Visit(
                line_number=line_no,
                visit_id=visit_id,
                tech_id=tech_id,
                site_id=site_id,
                check_in=cin,
                check_out=cout,
                climbed=climbed,
            )

            # Check overlap against accepted visits for this technician
            is_overlap = False
            for prev in tech_accepted_visits[tech_id]:
                if candidate.overlaps_with(prev):
                    is_overlap = True
                    errors.append(
                        ErrorItem(
                            line_no,
                            visit_id,
                            f"overlapping visit with {prev.visit_id}",
                        )
                    )
                    break

            if is_overlap:
                continue

            # Accepted visit
            tech_accepted_visits[tech_id].append(candidate)
            accepted_visits.append(candidate)

    return accepted_visits, errors
