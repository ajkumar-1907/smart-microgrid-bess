> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 03 BESS and PCS design

## Sizing (workbook `BESS_Sizing`, `PCS_Sizing`)
| Item | Value |
|---|---|
| Critical-load energy | 40 kW × 3 h = 120 kWh |
| Nominal capacity needed | 120 / (0.70 × 0.96) = 178.6 kWh → **200 kWh** (blueprint: 180.45 kWh using 0.95 efficiency) |
| Usable (20–90%) / delivered AC | 140 kWh / 134.4 kWh |
| **Backup from 90% SOC** | **3.36 h** (target ≥ 3 h: met) |
| **Backup guaranteed by the EMS reserve (50% SOC)** | **1.44 h** |
| PCS | 100 kW, 110 kVA, 139 A at 415 V, 0.5 C |
| Round trip (cells + PCS) | 0.96 × 0.96 = 92.2% |
| Auxiliary load | 1 kW continuous (cabinet HVAC, BMS); this costs about Rs 80,000 per year at the assumed tariff |

The 3 h target holds only when the pack is full. If the EMS also cycles the battery for peak shaving it must hold a reserve; the reserve SOC is therefore a design parameter. At a 50% reserve the guaranteed ride-through is 1.44 h, and the DG covers the rest of a longer outage. Raising the reserve to 65% guarantees 2.2 h at a small cost (see sensitivity).

## Battery model
SOC update with separate charge and discharge efficiencies, PCS power limit, SOC window, throughput-based equivalent full cycles (EFC) and an additive cycle + calendar fade estimate (6,000 cycles to 80% SOH, 15 years). Wear cost used by the optimiser: **Rs 4.05 per kWh** of DC throughput (pack price ÷ lifetime throughput).

## Results (S3, optimised)
* 42.8 equivalent full cycles per year, 5.76 MWh discharged, 92.2% realised round-trip efficiency, 1.5% capacity fade per year.
* S2 (rule-based) barely cycles (13.6 EFC) and sits at high SOC most of the year.
* Zero SOC violations in 35,040 intervals.
