"""Synthetic NPI portfolio: fiber products rolling out across data center
construction projects. Sites, products and vendors are invented."""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

AS_OF = date(2026, 12, 1)
SITES = ["Site-A (TX)", "Site-B (IA)", "Site-C (VA)", "Site-D (NE)"]

INTAKE = [
    # request_id, product, site, delivery_model, requester, strands, racks, need_by, stage, req_valid, pilot, fai, sop
    ["NPI-01", "864-strand MPO trunk", SITES[0], "self_perform", "Network Eng", "864", "40", "2027-05-01", "release", "y", SITES[0], "y", "SOP-114"],
    ["NPI-02", "High-density patch panel v3", SITES[1], "general_contractor", "Network Eng", "288", "24", "2027-04-15", "first_article", "y", SITES[1], "", ""],
    ["NPI-03", "Rollable ribbon cable", SITES[2], "design_build", "Deployment", "1728", "60", "2027-06-30", "pilot", "y", "", "", ""],
    ["NPI-04", "Pre-terminated rack harness", SITES[3], "general_contractor", "Deployment", "144", "", "2027-03-01", "requirements", "", "", "", ""],
    ["NPI-05", "Outdoor duct bank kit", SITES[0], "turnkey", "Site Ops", "0", "12", "2026-12-20", "intake", "", "", "", ""],
]

PROJECTS = [
    # project_id, site, delivery_model, budget, start, finish, pct_complete, actual_cost
    ["P-TX-1", SITES[0], "self_perform", 4_200_000, "2026-07-01", "2027-03-31", 58, 2_350_000],
    ["P-IA-1", SITES[1], "general_contractor", 6_800_000, "2026-06-01", "2027-05-31", 40, 3_250_000],
    ["P-VA-1", SITES[2], "design_build", 9_500_000, "2026-09-01", "2027-08-31", 18, 1_600_000],
    ["P-NE-1", SITES[3], "general_contractor", 3_100_000, "2026-05-01", "2027-01-31", 66, 2_000_000],
]

RISKS = [
    ["R1", "P-IA-1", "Splice crew vendor losing techs to competing site", 4, 4, "Vendor PM", "Weekly headcount review; second vendor qualified", "open"],
    ["R2", "P-VA-1", "Ribbon cable lead time extends past pilot date", 4, 5, "Supply Chain", "", "open"],
    ["R3", "P-TX-1", "Duct bank permit delay", 2, 4, "Site Ops", "Permit expediter engaged", "open"],
    ["R4", "P-NE-1", "Panel v3 first-article fails insertion-loss test", 3, 5, "NPI TPM", "", "open"],
    ["R5", "P-TX-1", "Winter weather slows outdoor work", 3, 2, "GC", "Schedule indoor work Jan-Feb", "open"],
    ["R6", "P-IA-1", "Change order backlog", 2, 3, "Cost Eng", "Weekly CO board", "closed"],
]

MATERIALS = [
    # project_id, item, need_by, order_date, lead_time_days
    ["P-TX-1", "MPO trunk 864f", "2027-01-15", "2026-10-01", 70],
    ["P-IA-1", "Patch panel v3", "2027-01-10", "2026-11-20", 60],
    ["P-VA-1", "Rollable ribbon 1728f", "2027-02-01", "", 120],
    ["P-NE-1", "Rack harness kits", "2027-03-15", "", 75],
    ["P-NE-1", "Splice trays", "2027-04-30", "", 30],
]


def _w(p, header, data):
    with open(p, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(data)


def generate(out: Path, seed: int = 3) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    _w(out / "intake.csv", ["request_id", "product", "site", "delivery_model", "requester",
                            "fiber_strands", "racks", "need_by", "stage", "requirements_validated",
                            "pilot_site", "fai_passed", "sop_id"], INTAKE)
    _w(out / "projects.csv", ["project_id", "site", "delivery_model", "budget", "start", "finish",
                              "pct_complete", "actual_cost"], PROJECTS)
    _w(out / "risks.csv", ["risk_id", "project_id", "description", "likelihood", "impact",
                           "owner", "mitigation", "status"], RISKS)
    _w(out / "materials.csv", ["project_id", "item", "need_by", "order_date", "lead_time_days"], MATERIALS)

    # 8 weeks of planned fiber terminations per site and contractor crew supply.
    base = {SITES[0]: 1500, SITES[1]: 2600, SITES[2]: 900, SITES[3]: 1200}
    crews = {SITES[0]: 9, SITES[1]: 12, SITES[2]: 6, SITES[3]: 7}
    work, supply = [], []
    for i in range(8):
        wk = (AS_OF + timedelta(days=7 * i)).isoformat()
        for s in SITES:
            ramp = 1 + 0.08 * i if s == SITES[1] else 1 + 0.02 * i
            work.append([s, wk, int(base[s] * ramp * rng.uniform(0.95, 1.05))])
            supply.append([s, wk, "Vendor-" + s[5], crews[s] - (2 if s == SITES[1] and i >= 5 else 0)])
    _w(out / "work.csv", ["site", "week_start", "terminations"], work)
    _w(out / "crews.csv", ["site", "week_start", "vendor", "techs"], supply)
