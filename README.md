# npictl

New product introduction (NPI) intake, stage gates and program controls for **fiber and network infrastructure rolling out across data center construction projects**. It turns six CSV exports into one program review report:

| Section | Question it answers |
|---|---|
| Portfolio KPIs | Which construction projects are over cost or behind schedule? (earned value: CPI, SPI, EAC, red/amber/green) |
| NPI intake and stage gates | Is each new product request complete, and what blocks it from passing its next gate? |
| Top open risks | What are the biggest risks (likelihood x impact), and which high risks have no mitigation? |
| Long-lead materials | Which materials arrive after they're needed, and what's the last date to order? |
| Fiber installation labor forecast | How many splice/termination technicians does each site need each week, and where are contractor crews short? |
| What-if | How much does a field tooling improvement (faster termination throughput) shrink the labor gap? |

Python standard library only. 21 pytest tests. See [`sample_report.md`](sample_report.md) for output on the bundled synthetic portfolio.

```bash
python -m npictl sample --out sample_data
python -m npictl report --data sample_data --productivity-gain 0.15 --out report.md
pip install pytest && python -m pytest
```

## How each rule works

**Intake validation.** A request bounces back to the requester if required fields are missing, the delivery model isn't one of `self_perform`, `general_contractor` or `design_build`, strand or rack counts aren't positive whole numbers, or the need-by date is under 90 days away (shorter than a realistic lead time).

**Stage gates:** intake → requirements → pilot → first article → release.

| To enter | Needs |
|---|---|
| requirements | an intake with no validation problems |
| pilot | requirements validated by the regional deployment team |
| first article | a named pilot site |
| release | a passed first-article inspection **and** a published SOP |

Requiring an SOP before release is the "standardize SOPs across data centers" part: a product can't scale to other sites until the way to install it is written down.

**Earned value.** Planned value = budget x share of the schedule elapsed. Earned value = budget x % complete. CPI = EV / actual cost, SPI = EV / PV, and EAC = budget / CPI (assumes current cost efficiency continues). Red if either index is under 0.90, amber under 0.95. Both are needed: in the sample, P-VA-1 is under budget (CPI 1.07) but badly behind schedule (SPI 0.72), and a cost-only view would call it healthy.

**Risk.** Score = likelihood (1-5) x impact (1-5). A score of 15 or more with no mitigation is flagged.

**Materials.** Order-by date = need-by minus lead time. Items already ordered are on time or late. Items not yet ordered are "order now" (under 14 days of slack), "not yet ordered", or "late even if ordered today", the escalation case.

**Labor.** Technicians needed = terminations x (1 + rework rate) / (terminations per hour x hours per week x utilization), with defaults of 5% rework, 6 terminations an hour, 40 hours and 80% utilization. The shortfall is rounded up to whole people and compared with the contractor crews booked per site and week. `--productivity-gain` models a field workflow improvement (for example, faster test-and-label in the installer app) as higher throughput.

## Sample results (synthetic, as of 2026-12-01)

- 4 projects, $23.6M budget, forecast $24.1M (+2.1%). Portfolio CPI 0.97, SPI 0.84. 3 red, 1 green.
- Intake: 1 of 5 requests fails intake (unknown delivery model, zero strands, need-by 19 days out). 3 are blocked at a gate, and 1 is released.
- Risks: 2 high risks have no mitigation (ribbon cable lead time, panel first-article failure).
- Materials: 2 items late, one of which is late even if ordered today.
- Labor: 67 technician-weeks short over 8 weeks, concentrated at Site-B, where demand ramps while the vendor loses 2 techs. A 15% throughput gain from tooling cuts that to 39.

The numbers are invented. The defaults (rework rate, terminations per hour) are placeholders to replace with real field data.

## Inputs

| File | Columns |
|---|---|
| `intake.csv` | request_id, product, site, delivery_model, requester, fiber_strands, racks, need_by, stage, requirements_validated, pilot_site, fai_passed, sop_id |
| `projects.csv` | project_id, site, delivery_model, budget, start, finish, pct_complete, actual_cost |
| `risks.csv` | risk_id, project_id, description, likelihood, impact, owner, mitigation, status |
| `materials.csv` | project_id, item, need_by, order_date, lead_time_days |
| `work.csv` | site, week_start, terminations |
| `crews.csv` | site, week_start, vendor, techs |
