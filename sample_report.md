# NPI program controls report (2026-12-01)

## Portfolio KPIs

4 construction projects, budget $23.60M, forecast at completion $24.10M (+2.1%). Portfolio CPI 0.97, SPI 0.84. Red: 3, amber: 0, green: 1.

| Project | Site | Delivery model | Budget | EAC | CPI | SPI | RAG |
|---|---|---|---:|---:|---:|---:|---|
| P-VA-1 | Site-C (VA) | design_build | $9.50M | $8.89M | 1.07 | 0.72 | red |
| P-IA-1 | Site-B (IA) | general_contractor | $6.80M | $8.12M | 0.84 | 0.80 | red |
| P-NE-1 | Site-D (NE) | general_contractor | $3.10M | $3.03M | 1.02 | 0.85 | red |
| P-TX-1 | Site-A (TX) | self_perform | $4.20M | $4.05M | 1.04 | 1.03 | green |

CPI = earned value / actual cost; SPI = earned value / planned value. Under 0.90 is red, under 0.95 amber.

## NPI intake and stage gates

| Request | Product | Stage | Intake problems | Blocks next gate |
|---|---|---|---|---|
| NPI-01 | 864-strand MPO trunk | release | none | ready |
| NPI-02 | High-density patch panel v3 | first_article | none | first-article inspection not passed; no SOP published |
| NPI-03 | Rollable ribbon cable | pilot | none | no pilot site named |
| NPI-04 | Pre-terminated rack harness | requirements | missing racks | requirements not validated by the deployment team |
| NPI-05 | Outdoor duct bank kit | intake | unknown delivery model 'turnkey'; fiber_strands must be a positive whole number; need-by 2026-12-20 is under 90 days away | intake has open problems |

## Top open risks (likelihood x impact)

| Risk | Project | Score | Owner | Mitigation | Flag |
|---|---|---:|---|---|---|
| R2: Ribbon cable lead time extends past pilot date | P-VA-1 | 20 | Supply Chain | - | high risk with no mitigation |
| R1: Splice crew vendor losing techs to competing site | P-IA-1 | 16 | Vendor PM | Weekly headcount review; second vendor qualified |  |
| R4: Panel v3 first-article fails insertion-loss test | P-NE-1 | 15 | NPI TPM | - | high risk with no mitigation |
| R3: Duct bank permit delay | P-TX-1 | 8 | Site Ops | Permit expediter engaged |  |
| R5: Winter weather slows outdoor work | P-TX-1 | 6 | GC | Schedule indoor work Jan-Feb |  |

## Long-lead materials

| Project | Item | Need by | Order by | Arrives | Status |
|---|---|---|---|---|---|
| P-TX-1 | MPO trunk 864f | 2027-01-15 | 2026-11-06 | 2026-12-10 | ok |
| P-IA-1 | Patch panel v3 | 2027-01-10 | 2026-11-11 | 2027-01-19 | late |
| P-VA-1 | Rollable ribbon 1728f | 2027-02-01 | 2026-10-04 | 2027-03-31 | late even if ordered today |
| P-NE-1 | Rack harness kits | 2027-03-15 | 2026-12-30 | 2027-02-14 | not yet ordered |
| P-NE-1 | Splice trays | 2027-04-30 | 2027-03-31 | 2026-12-31 | not yet ordered |

## Fiber installation labor forecast

Technicians needed = terminations x (1 + 5% rework) / (6 per hour x 40 h x 80% utilization).

| Site | Weeks short | Worst week | Techs short that week |
|---|---:|---|---:|
| Site-A (TX) | 3 of 8 | 2027-01-05 | 1 |
| Site-B (IA) | 8 of 8 | 2027-01-19 | 14 |
| Site-C (VA) | 0 of 8 | - | 0 |
| Site-D (NE) | 4 of 8 | 2026-12-29 | 1 |

Total technician-weeks short: **67**.

What-if: a field tooling change that raises termination throughput 15% cuts technician-weeks short from 67 to 39.
