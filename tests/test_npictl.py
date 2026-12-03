import math
from datetime import date

import pytest

from npictl import core
from npictl.cli import main, report
from npictl.sample import AS_OF, generate

TODAY = date(2026, 12, 1)


def intake(**kw):
    r = {"request_id": "N1", "product": "p", "site": "s", "delivery_model": "self_perform",
         "requester": "x", "fiber_strands": "144", "racks": "10", "need_by": "2027-06-01",
         "stage": "intake"}
    r.update(kw)
    return r


# ------------------------------------------------------------- intake/gates

def test_clean_intake_passes():
    assert core.validate_intake(intake(), TODAY) == []


@pytest.mark.parametrize("kw,expect", [
    ({"racks": ""}, "missing racks"),
    ({"delivery_model": "turnkey"}, "unknown delivery model"),
    ({"fiber_strands": "0"}, "fiber_strands must be a positive"),
    ({"fiber_strands": "lots"}, "fiber_strands must be a positive"),
    ({"need_by": "2027-01-15"}, "under 90 days"),
])
def test_intake_problems(kw, expect):
    assert any(expect in p for p in core.validate_intake(intake(**kw), TODAY))


def test_gates():
    assert core.gate_blockers(intake(racks=""), TODAY) == ["intake has open problems"]
    assert core.gate_blockers(intake(), TODAY) == []
    assert core.gate_blockers(intake(stage="requirements"), TODAY) == \
        ["requirements not validated by the deployment team"]
    assert core.gate_blockers(intake(stage="requirements", requirements_validated="y"), TODAY) == []
    assert core.gate_blockers(intake(stage="pilot"), TODAY) == ["no pilot site named"]
    assert len(core.gate_blockers(intake(stage="first_article"), TODAY)) == 2
    assert core.gate_blockers(intake(stage="first_article", fai_passed="y", sop_id="SOP-1"), TODAY) == []
    assert core.gate_blockers(intake(stage="release"), TODAY) == []


# -------------------------------------------------------------- earned value

def proj(pct, cost, start="2026-01-01", finish="2026-12-31", budget=1_000_000):
    return {"project_id": "P", "site": "S", "delivery_model": "gc", "budget": budget,
            "start": start, "finish": finish, "pct_complete": pct, "actual_cost": cost}


def test_evm_hand_calc():
    # Halfway through the schedule (182/364 days), 40% done, spent 500k.
    e = core.evm(proj(40, 500_000), date(2026, 7, 2))
    assert e.pv == pytest.approx(500_000)
    assert e.ev == pytest.approx(400_000)
    assert e.cpi == pytest.approx(0.8)
    assert e.spi == pytest.approx(0.8)
    assert e.eac == pytest.approx(1_250_000)
    assert e.rag == "red"


def test_evm_green_and_amber():
    assert core.evm(proj(50, 500_000), date(2026, 7, 2)).rag == "green"
    assert core.evm(proj(47, 500_000), date(2026, 7, 2)).rag == "amber"   # CPI 0.94


def test_evm_before_start_and_no_cost():
    e = core.evm(proj(0, 0), date(2025, 6, 1))
    assert e.pv == 0 and math.isnan(e.cpi) and math.isnan(e.spi)


# --------------------------------------------------------------------- risk

def test_risk_flags():
    r = {"likelihood": "4", "impact": "4", "mitigation": "", "status": "open"}
    assert core.risk_score(r) == 16
    assert core.risk_flags(r) == ["high risk with no mitigation"]
    assert core.risk_flags({**r, "mitigation": "plan"}) == []
    assert core.risk_flags({**r, "impact": "3"}) == []           # score 12, not high
    assert core.risk_flags({**r, "status": "closed"}) == []


# -------------------------------------------------------------------- labor

def test_techs_needed_hand_calc():
    cfg = core.LaborCfg(terminations_per_hour=6, hours_per_week=40, utilization=0.8, rework_rate=0.05)
    # 1920 terminations * 1.05 / (6 * 40 * 0.8 = 192) = 10.5 techs
    assert core.techs_needed(1920, cfg) == pytest.approx(10.5)
    faster = core.LaborCfg(productivity_gain=0.5)
    assert core.techs_needed(1920, faster) == pytest.approx(7.0)


def test_labor_plan_shortfall_rounds_up():
    work = [{"site": "S", "week_start": "2026-12-01", "terminations": "1920"}]
    crews = [{"site": "S", "week_start": "2026-12-01", "techs": "10"}]
    (w,) = core.labor_plan(work, crews, core.LaborCfg())
    assert w.shortfall == 1      # need 10.5 -> 11 people, have 10
    crews[0]["techs"] = "11"
    assert core.labor_plan(work, crews, core.LaborCfg())[0].shortfall == 0


def test_labor_site_with_no_crew_is_fully_short():
    work = [{"site": "S", "week_start": "2026-12-01", "terminations": "192"}]
    (w,) = core.labor_plan(work, [], core.LaborCfg(rework_rate=0))
    assert w.available == 0 and w.shortfall == 1


# ---------------------------------------------------------------- materials

@pytest.mark.parametrize("order,lead,need,expect", [
    ("2026-11-01", 30, "2027-01-01", "ok"),
    ("2026-11-01", 90, "2027-01-01", "late"),
    ("", 30, "2027-03-01", "not yet ordered"),
    ("", 30, "2027-01-10", "order now"),          # arrives 12-31, 10 days of slack
    ("", 60, "2027-01-10", "late even if ordered today"),
])
def test_material_status(order, lead, need, expect):
    r = {"need_by": need, "order_date": order, "lead_time_days": lead}
    assert core.material_status(r, TODAY)[0] == expect


def test_order_by():
    assert core.order_by({"need_by": "2027-01-31", "lead_time_days": 30}) == date(2027, 1, 1)


# --------------------------------------------------------------- end to end

def test_sample_report(tmp_path):
    generate(tmp_path)
    text = report(tmp_path, AS_OF, 0.15)
    for h in ("Portfolio KPIs", "stage gates", "Top open risks", "Long-lead materials",
              "labor forecast", "What-if"):
        assert h in text
    assert "high risk with no mitigation" in text
    assert main(["report", "--data", str(tmp_path), "--out", str(tmp_path / "r.md")]) == 0
