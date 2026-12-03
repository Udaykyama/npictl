"""Command line entry point.

    python -m npictl sample --out sample_data
    python -m npictl report --data sample_data [--productivity-gain 0.15] [--out report.md]
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from . import core
from .sample import AS_OF, generate


def money(x: float) -> str:
    return f"${x / 1e6:.2f}M"


def report(data: Path, as_of: date, gain: float = 0.0) -> str:
    out = [f"# NPI program controls report ({as_of})", ""]

    # Portfolio KPIs
    evs = [core.evm(r, as_of) for r in core.rows(data / "projects.csv")]
    bac = sum(e.bac for e in evs)
    eac = sum(e.eac for e in evs)
    tot_ev, tot_pv, tot_ac = (sum(getattr(e, a) for e in evs) for a in ("ev", "pv", "ac"))
    out += ["## Portfolio KPIs", "",
            f"{len(evs)} construction projects, budget {money(bac)}, forecast at completion "
            f"{money(eac)} ({(eac - bac) / bac:+.1%}). Portfolio CPI {tot_ev / tot_ac:.2f}, "
            f"SPI {tot_ev / tot_pv:.2f}. Red: {sum(e.rag == 'red' for e in evs)}, "
            f"amber: {sum(e.rag == 'amber' for e in evs)}, green: {sum(e.rag == 'green' for e in evs)}.", "",
            "| Project | Site | Delivery model | Budget | EAC | CPI | SPI | RAG |",
            "|---|---|---|---:|---:|---:|---:|---|"]
    for e in sorted(evs, key=lambda e: min(e.cpi, e.spi)):
        out.append(f"| {e.project_id} | {e.site} | {e.delivery_model} | {money(e.bac)} | {money(e.eac)} | "
                   f"{e.cpi:.2f} | {e.spi:.2f} | {e.rag} |")
    out += ["", "CPI = earned value / actual cost; SPI = earned value / planned value. "
            "Under 0.90 is red, under 0.95 amber.", ""]

    # Intake and gates
    out += ["## NPI intake and stage gates", "",
            "| Request | Product | Stage | Intake problems | Blocks next gate |", "|---|---|---|---|---|"]
    for r in core.rows(data / "intake.csv"):
        probs = core.validate_intake(r, as_of)
        blocks = core.gate_blockers(r, as_of)
        out.append(f"| {r['request_id']} | {r['product']} | {r['stage']} | "
                   f"{'; '.join(probs) or 'none'} | {'; '.join(blocks) or 'ready'} |")
    out.append("")

    # Risks
    risks = sorted((r for r in core.rows(data / "risks.csv") if r["status"] == "open"),
                   key=lambda r: -core.risk_score(r))
    out += ["## Top open risks (likelihood x impact)", "",
            "| Risk | Project | Score | Owner | Mitigation | Flag |", "|---|---|---:|---|---|---|"]
    for r in risks:
        out.append(f"| {r['risk_id']}: {r['description']} | {r['project_id']} | {core.risk_score(r)} | "
                   f"{r['owner']} | {r['mitigation'] or '-'} | {'; '.join(core.risk_flags(r))} |")
    out.append("")

    # Materials
    out += ["## Long-lead materials", "", "| Project | Item | Need by | Order by | Arrives | Status |",
            "|---|---|---|---|---|---|"]
    for r in core.rows(data / "materials.csv"):
        st, arr = core.material_status(r, as_of)
        out.append(f"| {r['project_id']} | {r['item']} | {r['need_by']} | {core.order_by(r)} | {arr} | {st} |")
    out.append("")

    # Labor
    work, crews = core.rows(data / "work.csv"), core.rows(data / "crews.csv")
    base = core.labor_plan(work, crews, core.LaborCfg())
    out += ["## Fiber installation labor forecast", "",
            "Technicians needed = terminations x (1 + 5% rework) / (6 per hour x 40 h x 80% utilization).", "",
            "| Site | Weeks short | Worst week | Techs short that week |", "|---|---:|---|---:|"]
    sites = sorted({w.site for w in base})
    for s in sites:
        ws = [w for w in base if w.site == s]
        short = [w for w in ws if w.shortfall]
        worst = max(ws, key=lambda w: w.shortfall)
        out.append(f"| {s} | {len(short)} of {len(ws)} | {worst.week if short else '-'} | {worst.shortfall} |")
    total = sum(w.shortfall for w in base)
    out.append(f"\nTotal technician-weeks short: **{total}**.")
    if gain:
        alt = core.labor_plan(work, crews, core.LaborCfg(productivity_gain=gain))
        alt_total = sum(w.shortfall for w in alt)
        out.append(f"\nWhat-if: a field tooling change that raises termination throughput "
                   f"{gain:.0%} cuts technician-weeks short from {total} to {alt_total}.")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="npictl", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--out", type=Path, default=Path("sample_data"))
    r = sub.add_parser("report")
    r.add_argument("--data", type=Path, default=Path("sample_data"))
    r.add_argument("--as-of", type=date.fromisoformat, default=AS_OF)
    r.add_argument("--productivity-gain", type=float, default=0.0)
    r.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    if a.cmd == "sample":
        generate(a.out)
        print(f"wrote {a.out}/")
        return 0
    text = report(a.data, a.as_of, a.productivity_gain)
    if a.out:
        a.out.write_text(text)
        print(f"wrote {a.out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
