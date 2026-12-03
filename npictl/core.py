"""NPI intake, stage gates, program controls (earned value), risk, labor and
materials checks for fiber/network infrastructure rollouts.

All inputs are flat CSVs (see README). Every rule is written so it can be
stated in one sentence in a program review.
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


def rows(p: Path) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def d(s: str) -> date | None:
    s = (s or "").strip()
    return date.fromisoformat(s) if s else None


# --------------------------------------------------------------- intake

DELIVERY_MODELS = {"self_perform", "general_contractor", "design_build"}
STAGES = ["intake", "requirements", "pilot", "first_article", "release"]
REQUIRED = ["request_id", "product", "site", "delivery_model", "requester",
            "fiber_strands", "racks", "need_by"]


def validate_intake(r: dict, as_of: date, min_lead_days: int = 90) -> list[str]:
    """Problems that should bounce an NPI request back to the requester."""
    problems = [f"missing {f}" for f in REQUIRED if not (r.get(f) or "").strip()]
    if r.get("delivery_model") and r["delivery_model"] not in DELIVERY_MODELS:
        problems.append(f"unknown delivery model '{r['delivery_model']}'")
    for f in ("fiber_strands", "racks"):
        v = (r.get(f) or "").strip()
        if v and (not v.isdigit() or int(v) <= 0):
            problems.append(f"{f} must be a positive whole number")
    nb = d(r.get("need_by", "")) if (r.get("need_by") or "").strip() else None
    if nb and (nb - as_of).days < min_lead_days:
        problems.append(f"need-by {nb} is under {min_lead_days} days away")
    return problems


def gate_blockers(r: dict, as_of: date) -> list[str]:
    """What stops a request moving to its next stage.

    intake -> requirements needs an intake with no validation problems
    requirements -> pilot needs validated requirements
    pilot -> first_article needs a named pilot site
    first_article -> release needs a passed first-article inspection and an SOP
    """
    stage = r.get("stage", "intake")
    nxt = STAGES[STAGES.index(stage) + 1] if stage != "release" else None
    b = []
    if nxt == "requirements" and validate_intake(r, as_of):
        b.append("intake has open problems")
    if nxt == "pilot" and r.get("requirements_validated") != "y":
        b.append("requirements not validated by the deployment team")
    if nxt == "first_article" and not r.get("pilot_site"):
        b.append("no pilot site named")
    if nxt == "release":
        if r.get("fai_passed") != "y":
            b.append("first-article inspection not passed")
        if not r.get("sop_id"):
            b.append("no SOP published")
    return b


# --------------------------------------------------------- earned value

@dataclass
class EVM:
    project_id: str
    site: str
    delivery_model: str
    bac: float   # budget at completion
    pv: float    # planned value: budget for work scheduled to date
    ev: float    # earned value: budget for work actually done
    ac: float    # actual cost to date

    @property
    def cpi(self) -> float:
        return self.ev / self.ac if self.ac else float("nan")

    @property
    def spi(self) -> float:
        return self.ev / self.pv if self.pv else float("nan")

    @property
    def eac(self) -> float:
        """Estimate at completion, assuming current cost efficiency continues."""
        return self.bac / self.cpi if self.cpi and not math.isnan(self.cpi) else float("nan")

    @property
    def rag(self) -> str:
        worst = min(self.cpi, self.spi)
        return "red" if worst < 0.90 else "amber" if worst < 0.95 else "green"


def evm(r: dict, as_of: date) -> EVM:
    start, finish = d(r["start"]), d(r["finish"])
    bac = float(r["budget"])
    planned = min(max((as_of - start).days / (finish - start).days, 0.0), 1.0)
    return EVM(r["project_id"], r["site"], r["delivery_model"], bac,
               bac * planned, bac * float(r["pct_complete"]) / 100, float(r["actual_cost"]))


# ----------------------------------------------------------------- risk

def risk_score(r: dict) -> int:
    return int(r["likelihood"]) * int(r["impact"])


def risk_flags(r: dict) -> list[str]:
    f = []
    if r["status"] == "open" and risk_score(r) >= 15 and not r.get("mitigation"):
        f.append("high risk with no mitigation")
    return f


# ---------------------------------------------------------------- labor

@dataclass
class LaborCfg:
    terminations_per_hour: float = 6.0   # per technician, splice + test + label
    hours_per_week: float = 40.0
    utilization: float = 0.80            # travel, safety briefings, access waits
    rework_rate: float = 0.05            # failed tests redone
    productivity_gain: float = 0.0       # what-if: tooling improvement


def techs_needed(terminations: int, cfg: LaborCfg) -> float:
    rate = cfg.terminations_per_hour * (1 + cfg.productivity_gain)
    return terminations * (1 + cfg.rework_rate) / (rate * cfg.hours_per_week * cfg.utilization)


@dataclass
class LaborWeek:
    site: str
    week: date
    terminations: int
    needed: float
    available: int

    @property
    def shortfall(self) -> int:
        return max(math.ceil(self.needed - 1e-9) - self.available, 0)


def labor_plan(work: list[dict], crews: list[dict], cfg: LaborCfg) -> list[LaborWeek]:
    demand: dict[tuple[str, date], int] = defaultdict(int)
    for w in work:
        demand[(w["site"], d(w["week_start"]))] += int(w["terminations"])
    supply: dict[tuple[str, date], int] = defaultdict(int)
    for c in crews:
        supply[(c["site"], d(c["week_start"]))] += int(c["techs"])
    return [LaborWeek(s, wk, n, techs_needed(n, cfg), supply.get((s, wk), 0))
            for (s, wk), n in sorted(demand.items())]


# ------------------------------------------------------------ materials

def order_by(r: dict) -> date:
    """Latest date an order can be placed and still arrive by need-by."""
    return d(r["need_by"]) - timedelta(days=int(r["lead_time_days"]))


def material_status(r: dict, as_of: date) -> tuple[str, date]:
    """(status, expected arrival). Not ordered items assume an order today."""
    need, lead = d(r["need_by"]), timedelta(days=int(r["lead_time_days"]))
    ordered = d(r.get("order_date", ""))
    arrival = (ordered or as_of) + lead
    if arrival <= need:
        return ("ok" if ordered else "order now" if (need - arrival).days < 14 else "not yet ordered"), arrival
    return ("late" if ordered else "late even if ordered today"), arrival
