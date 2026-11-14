"""SLA Audit and Site Visit Frequency Report (Stretch Goal)."""

from __future__ import annotations
from typing import Dict, List
import io

from src.models import Site, VisitResult


def generate_sla_audit_report(sites: Dict[str, Site], visit_results: List[VisitResult]) -> str:
    """Generate SLA audit report summarizing visit frequencies, hours, and distinct crew per site."""
    out = io.StringIO()

    # Aggregate by site_id
    site_visits: Dict[str, List[VisitResult]] = {s_id: [] for s_id in sites}
    for vr in visit_results:
        s_id = vr.visit.site_id
        if s_id in site_visits:
            site_visits[s_id].append(vr)

    out.write("=" * 86 + "\n")
    out.write("TELECOM TOWER INFRASTRUCTURE - SITE SLA AUDIT & VISIT FREQUENCY REPORT\n")
    out.write("-" * 86 + "\n")
    out.write(f"{'Site ID':<10}{'Type':<6}{'Height(m)':<11}{'Dist(km)':<11}{'Visits':<8}{'Techs':<8}{'Climbs':<8}{'Hours':<8}\n")
    out.write("-" * 86 + "\n")

    total_visits = 0
    total_climbs = 0
    total_minutes = 0

    for site_id in sorted(sites.keys()):
        site = sites[site_id]
        v_list = site_visits[site_id]
        visits_count = len(v_list)
        distinct_techs = len(set(v.visit.technician_id for v in v_list))
        climbs_count = sum(1 for v in v_list if v.visit.climbed)
        site_minutes = sum(v.duration_minutes for v in v_list)
        site_hours = site_minutes / 60.0

        total_visits += visits_count
        total_climbs += climbs_count
        total_minutes += site_minutes

        out.write(
            f"{site.site_id:<10}"
            f"{site.tower_type:<6}"
            f"{site.height_m:<11.1f}"
            f"{site.distance_km:<11.1f}"
            f"{visits_count:<8}"
            f"{distinct_techs:<8}"
            f"{climbs_count:<8}"
            f"{site_hours:<8.2f}\n"
        )

    out.write("-" * 86 + "\n")
    out.write(f"FLEET TOTALS:\n")
    out.write(f"  Total Sites Monitored: {len(sites)}\n")
    out.write(f"  Total Accepted Visits: {total_visits}\n")
    out.write(f"  Total Tower Climbs   : {total_climbs}\n")
    out.write(f"  Total Crew Hours     : {total_minutes / 60.0:.2f} hrs\n")
    out.write("=" * 86 + "\n")

    return out.getvalue()
