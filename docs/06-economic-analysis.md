> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 06 Techno-economic analysis

All tariff and cost inputs are **assumptions** (`config/tariff_parameters.yaml`): Rs 9.0/kWh base energy with ±20% ToD, Rs 250/kVA-month demand charge (billed on max(MD, 80% of 200 kVA contract demand)), PV Rs 40/Wp, LiFePO₄ Rs 17,000/kWh, PCS Rs 6,500/kW, Rs 13 lakh for EMS, civil and electrical. 20-year horizon, 10% discount rate, 3% energy escalation. I could not retrieve the current DERC schedule, so verify the tariff before quoting any number.

## Annual electricity cost (SOC-adjusted)
| Scenario | Annual cost | vs S0 | Peak kVA |
|---|---|---|---|
| S0 building + EV | Rs 56.41 lakh | n/a | 210.0 |
| S1 + PV | Rs 45.97 lakh | −18.5% | 205.1 |
| S2 + BESS rule-based | Rs 46.28 lakh | −17.9% | 200.0 |
| S3 + BESS optimised | Rs 45.89 lakh | −18.6% | 175.3 |

## Investment view
| Case | CAPEX | Year-1 saving | NPV (20 y, 10%) | IRR | Payback |
|---|---|---|---|---|---|
| PV (S1 vs S0) | Rs 29.9 lakh | Rs 10.4 lakh | **+Rs 68.5 lakh** | 35.2% | 3.0 y |
| BESS (S3 vs S1) | Rs 53.5 lakh | Rs 0.08 lakh | **−Rs 66.0 lakh** | n/a | never |
| Whole system (S3 vs S0) | Rs 83.4 lakh | Rs 10.5 lakh | +Rs 2.6 lakh | 10.4% | 8.2 y (18.8 y discounted) |

## Reading the result honestly
* **The PV array carries the economics.** It pays back in about three years.
* **At these prices the battery does not pay back on bill savings.** Peak shaving cuts the demand charge by about Rs 74,000 per year, but the 1 kW auxiliary load and conversion losses add about Rs 66,000, leaving Rs 7,900. A smaller battery is not better either: the sweep (`battery_sizing_sweep.csv`) shows NPV falling steadily with capacity, from −Rs 34 lakh at 50 kWh to −Rs 88 lakh at 300 kWh, while peak demand falls from 205 to 171 kVA. The blueprint's illustrative curve with a minimum at 200 kWh is not reproduced.
* **Sensitivities** (`sensitivity.csv`): even with a demand charge of Rs 800/kVA-month the saving is only Rs 1.7 lakh per year; with a Rs 10,000/kWh pack NPV is still −Rs 41 lakh; the combination of 0.3 kW auxiliary load, Rs 600/kVA-month and a Rs 13,000/kWh pack reaches −Rs 40 lakh. No tested case is positive.
* The battery is therefore a **resilience and demand-reduction asset**, not a bill-saving asset, under this tariff. Its value should be judged on avoided outage cost, and on larger demand charges or capacity incentives if the DISCOM offers them. The avoided diesel on an assumed 40 outage hours per year is only about Rs 5,000 per year.
* A defensible recommendation from this study: build the PV array, size the BESS for the backup requirement only (the 100–150 kWh range limits NPV loss), or defer it until pack prices or demand charges change.
