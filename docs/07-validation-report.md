> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 07 Validation report

`pytest` runs 28 tests in about 4 seconds (also in GitHub Actions). Annual results come from `python run_all.py` (about 4 minutes on one core).

| ID | Condition | Check | Result |
|---|---|---|---|
| T01 | Normal grid | power balance residual < 1e-6 kW, all scenarios | pass |
| T02 | Maximum solar | PV ≤ 60 kW inverter; curtailed < 2% of PV | pass |
| T03 | Cloud cover | PV × 0.15 for 3 days, no export, reserve held | pass |
| T04 | Peak demand | optimiser reduces June peak by > 5 kVA | pass |
| T05 | All EV chargers requested | DLM keeps building + EV ≤ 210 kVA | pass |
| T06 | SOC 20% | no discharge below the minimum | pass |
| T07 | SOC 90% | no charging above the maximum | pass |
| T08 | High tariff | rule-based discharge only in peak intervals | pass |
| T09 | Low tariff | optimiser charges at low price, discharges at high | pass |
| T10 | Grid outage | BESS carries 40 kW for 3 h from 90% SOC without DG | pass |
| T11 | Insufficient reserve | from 50% SOC the DG is requested after about 1.25 h | pass |
| T12 | Grid restoration | SOC stays inside window (energy model only) | pass |
| T13 | Battery fault | BESS isolated, DG serves load | pass |
| T14 | Communication failure | grid-only fallback within limits | pass |
| T15 | Reverse flow | grid power ≥ 0 in every interval | pass |
| T16 | Overload risk | uncontrolled EV exceeds 210 kVA in 484 intervals; DLM never does | pass |
| T17 | Annual simulation | 35,040 intervals, SOC window respected, balance closes | pass |
| T18 | Extreme summer | first week of June (peak-load month) within limit | pass |
| T19 | Extended cloud | 5 days at 10% PV, reserve held | pass |
| T20 | End-of-year SOC | end SOC ≥ start SOC (no artificial savings) | pass |

Annual run (S3): 0 SOC violations, 0 intervals above the 210 kVA design limit, 0 export intervals, power-balance error 0.0 kW.

**What these tests do not cover.** T10–T14 are energy-level checks. Voltage and frequency response, black-start of the grid-forming PCS, re-synchronisation and protection coordination need the Simscape Electrical model (not built here). Weather, tariff and costs are synthetic or assumed, so absolute results are indicative, but the scenario comparisons use identical inputs and are internally consistent.
