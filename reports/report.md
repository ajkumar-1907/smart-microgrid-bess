---
title: "Design, Simulation and Techno-Economic Optimisation of a Smart Commercial Building Microgrid"
subtitle: "Solar PV, Battery Energy Storage and EV Charging, Part 3 of the G+2 Commercial Building Series"
author: "Anuj Kumar, Electrical Engineering, Delhi Technological University"
date: "December 2026"
---

> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.


# Abstract

This report presents the design and a full-year, 15-minute simulation (35,040 intervals) of a microgrid for a G+2 commercial office in Delhi: 74.8 kWp rooftop PV, a 200 kWh LiFePO4 battery with a 100 kW bidirectional PCS, and 94 kW of EV charging under dynamic load management, behind an existing 315 kVA transformer with a 210 kVA design limit. A rule-based and a linear-programming energy management system are compared on identical inputs. With synthetic Delhi weather and assumed tariff and prices, the PV array lowers annual electricity cost by 18.5% (NPV +Rs 68.5 lakh, payback 3.0 years). The optimised battery dispatch cuts peak grid demand by 16.5% to 175 kVA, but at the assumed prices the battery does not pay back on bill savings (incremental NPV -Rs 66.0 lakh); its value is resilience (3.36 h of critical-load backup from full charge). Weather, tariff and costs are assumptions and the electrical-transient model is not built; these limits are stated throughout.


# Design basis

Part 3 of the G+2 commercial building series. Parts 1 and 2 are `building-electrical-design-g2` and `ev-charging-design`.

## Site and network
| Item | Value | Source |
|---|---|---|
| Building | G+2 commercial office, 1,800 m² floor area, 600 m² gross roof | Blueprint |
| Supply | 11 kV, 50 Hz, 315 kVA 11/0.433 kV Dyn11, Z = 4.5% | Part 1 |
| LT system | 415 V nominal (433 V is the no-load tap), TN-S | Part 1 |
| Design limit on transformer | 315 × 0.8 / 1.2 = **210 kVA** | Parts 1 and 2 |
| DG / UPS / APFC | 320 kVA / 30 kVA / 75 kVAr | Part 1 |

## Demand reconciliation (the blueprint asked for this before anything else)
* Part 1 total maximum demand was 182 kVA. It still contained feeder F09 (2 × 7.4 kW EV provision).
* Part 2 removed F09 and added a dedicated EV DB, leaving **non-EV demand of 166.12 kW / 89.03 kVAr before diversity**, which becomes **149.51 kW / 80.13 kVAr (169.6 kVA) after 0.9 diversity**.
* This project uses the Part 2 figure as the baseline. 182 kVA is not used.
* EV: 4 × 7.4 kW AC + 2 × 30 kW DC, **94.03 kW connected input**, power factor 0.99, dynamic load management (DLM) caps EV power so building + EV ≤ 210 kVA.
* Voltage: the blueprint quotes 433 V for the PCS current (133.3 A). The workbook uses 415 V (139.1 A) because that is the system voltage in Parts 1 and 2; both values are shown in `PCS_Sizing`.

## Microgrid components (preliminary, from the blueprint)
75 kWp PV (136 × 550 Wp = 74.8 kWp) with a 60 kW inverter; 200 kWh LiFePO₄ BESS; 100 kW bidirectional PCS; 40 kW critical load; SOC window 20–90%; AC-coupled at the main LT panel.

## Time base and data
* One non-leap year (2026), 15-minute steps: **35,040 intervals**.
* `building_load.csv`: Part 2's office profile at design MD, scaled by weekday/Saturday/Sunday/holiday occupancy and an outdoor-temperature-driven HVAC share (46% of MD, following Part 1's feeder split), plus 3% AR(1) noise.
* `solar_weather.csv`: **synthetic** 15-minute irradiance and temperature for Delhi built from monthly clearness-index and temperature climatology (Erbs diffuse model, daily overcast draws, intraday cloud AR(1)). Replace with PVGIS / NASA POWER data for a bankable yield.
* `ev_sessions.csv` / `ev_demand.csv`: 2,937 synthetic sessions on about 250 working days (mean 20 kWh).
* `tariff_schedule.csv`: ToD tariff with **assumed** rates (see `config/tariff_parameters.yaml`).

## Scenarios
| ID | Configuration |
|---|---|
| S0 | Building + EV (with DLM) |
| S1 | S0 + rooftop PV (zero export, surplus curtailed) |
| S2 | S1 + BESS, rule-based EMS (V1) |
| S3 | S1 + BESS, optimisation EMS (V2, monthly LP) |

All four use the identical load, EV, PV and price series.


# Solar PV design

* 136 × 550 Wp modules = **74.8 kWp**, 353.6 m² of module area (59% of the 600 m² gross roof), 60 kW inverter, DC/AC ratio **1.25**.
* Strings: 8 × 17 modules, Voc(17) ≈ 850 V at 25 °C. Check the cold-morning Voc (Delhi minimum 3 °C in the dataset) against the inverter maximum before ordering.
* Layout (`MG-PV-LAYOUT-001`): 8 rows × 17, portrait, **15° tilt**, row pitch 2.96 m (no inter-row shading at winter-solstice noon). The array occupies about 455 m² with row spacing. Plant (9 VRF outdoor units, lift machine room, water tank) sits in the north strip so it cannot shade modules. At the blueprint's 28° tilt the 8 rows would need 27.2 m of the 30 m roof depth, leaving no room for the VRF units, which is why 15° was chosen. Structural loading, parapet height and fire-fighter access are open items.
* Model: solar geometry → Erbs diffuse split → isotropic-sky transposition → NOCT cell temperature, −0.35%/°C → 17% system losses (dust, wiring, mismatch, availability) → 98% inverter efficiency → clip at 60 kW.

## Result (synthetic weather)
| Quantity | Value |
|---|---|
| GHI (synthetic) | 1,849 kWh/m²/yr |
| Annual AC energy | **110.7 MWh** (blueprint hand estimate 98.3 MWh at 4.5 PSH, PR 0.80) |
| Specific yield | 1,480 kWh/kWp, capacity factor 16.9% |
| Peak AC output | 57.3 kW (below the 60 kW inverter limit, so no clipping at 15° tilt) |
| Curtailed (zero-export) | 0.65 MWh (0.6%) |

The simulation is 13% above the hand estimate; the gap comes from the hand estimate's assumed 4.5 peak sun hours and PR of 0.80 versus the simulated irradiance and loss chain. Treat both as preliminary until real Delhi weather is loaded. `figures/monthly_pv_and_peaks.png` shows the monthly profile (monsoon dip in July–August).


![Monthly PV generation and monthly peak apparent power](../results/figures/monthly_pv_and_peaks.png)


# BESS and PCS design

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


![Backup ride-through from simulated SOC](../results/figures/backup_ridethrough.png)


# EMS algorithms

Safety and equipment limits override economics in both versions.

## V1 rule-based (`src/ems_rule_based.py`)
Each 15-minute step, in priority order:
1. PV serves load; surplus charges the BESS (PCS and SOC-max limits); anything left is curtailed (zero export).
2. **Peak shaving**: if grid apparent power would exceed the threshold `S_thr`, discharge just enough, never below the reserve SOC.
3. **Tariff dispatch** (optional): during peak-tariff intervals, discharge to cover load.
4. **Valley filling** (optional): outside peak hours, grid-charge while staying under 95% of the threshold.

The threshold and the two options are tuned by grid search on the annual data, scoring total cost including battery wear and the value of any energy left in the pack. Selected: `S_thr = 170 kVA`, valley filling on, tariff dispatch off. Tariff arbitrage is rejected by the economics: summer peak–off-peak spread is Rs 3.6/kWh, below the Rs 4.05/kWh wear cost (and below that after losses).

## V2 optimisation (`src/ems_optimised.py`)
A linear program per month (HiGHS through SciPy), solved with perfect foresight of load, PV and price:

minimise Σ price·P_grid·Δt + demand_rate·S_peak + c_wear·Σ P_dis·Δt + large penalty on exceeding 210 kVA

subject to the power balance, SOC dynamics, PCS limit, SOC window including the backup reserve, zero export, and S_t ≥ cosθ·P_t + sinθ·Q_t for six angles (outer linearisation of √(P²+Q²)) with S_peak ≥ S_t. End-of-month SOC ≥ start SOC, so the pack cannot be drained to manufacture savings. No explicit simultaneous charge/discharge constraint is needed: with η < 1 and a positive wear cost the LP never benefits from it (checked in `tests/test_ems.py`).

## What the comparison shows
| | S2 rule-based | S3 optimised |
|---|---|---|
| Peak grid demand | 200.0 kVA | **175.3 kVA** |
| Annual cost vs S1 (PV only) | +Rs 31,000 (worse) | −Rs 7,900 |
| Equivalent full cycles | 13.6 | 42.8 |

The optimiser's peak shaving comes from charging overnight and holding enough energy for the monthly peak, something the simple rules cannot do without a forecast. Caveat: V2 assumes perfect forecasts, so its numbers are an upper bound. A forecast-error study (persistence or day-ahead forecasts with noise) is the natural next step.


![Peak-demand day](../results/figures/daily_profile_peak_day.png)

![Active winter day](../results/figures/daily_profile_active_winter_day.png)

![EV charging with DLM](../results/figures/ev_dlm_day.png)


# Protection and interlocking

See `MG-PROT-001`, `MG-EL-SLD-001/002/003` and the `Protection` and `Cable_Schedule` sheets.

* **Fault level**: grid-only LV fault level 9.74 kA (infinite source, Z = 4.5%) plus PCS (≈1.2 × In = 0.17 kA) and PV inverter (≈1.1 × In = 0.09 kA) contributions = 10.0 kA, well inside the 25 kA MLTP rating. DG and grid are interlocked and never add. Inverter contributions are assumptions to confirm with vendor data.
* **Feeders** (Al XLPE, Havells data from Part 1; 45 °C and grouping derating 0.87 × 0.71): PCS feeder 160 A breaker, 3.5C × 120 mm², 30 m, ΔV 0.6%; PV inverter feeder 100 A, 3.5C × 70 mm², 40 m, ΔV 0.8%.
* **PCC protection**: 27/59, 81U/O, ROCOF/vector shift (anti-islanding), 32R reverse power (zero export), 50/51 and 50N/51N, 25 check-synchronism before re-closing.
* **Interlocks**: PCC ACB and DG ACB mechanically and electrically interlocked; PCS closes onto a dead bus only when the PCC is open; PV runs in island mode only if the PCS forms voltage (confirm with both vendors).
* **BESS safety**: BMS trip to DC contactor and PCS breaker; detection and suppression per IEC 62619 and the local fire code; e-stops hardwired, independent of the network.
* **Standards** listed in the blueprint (IEEE 2030.7/2030.8, 1547, IEC 62116, 62109, 62619, 62933, 62477-1, 60364, IS 732, IS 3043, CEA Regulations 2023) are references only. Compliance is not claimed.


![Transformer loading duration](../results/figures/transformer_loading_duration.png)


# Techno-economic analysis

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


![Scenario comparison](../results/figures/scenario_comparison.png)

![Battery size sensitivity](../results/figures/battery_sizing_sensitivity.png)

![Cumulative cash flow](../results/figures/cumulative_cash_flow.png)

![Annual energy flows](../results/figures/annual_energy_flows.png)


# Validation report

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


# Limitations and open items

**Data**
* Weather is synthetic. Load PVGIS / NASA POWER hourly data for Delhi and rerun `run_all.py`.
* Building load is Part 2's profile plus a weather model, not metered data.
* Tariff structure follows the DERC time-of-day pattern but the rates and hours are assumed. Costs are indicative, not quotes.

**Modelling**
* V2 EMS uses perfect foresight (upper bound). No forecast-error study yet.
* The EV DLM only sees the building load (as in Part 2), not PV or the battery; a microgrid-aware DLM could admit more EV power at the same grid limit.
* 621 of 2,937 EV sessions (21%) find no free bay under the synthetic arrival pattern; delivered energy for accepted sessions is 96.2%, not 100%. Both come from the session generator, not from the DLM design, and should be replaced with real usage data.
* Reactive power: PCS and PV run at unity power factor; the APFC is not credited in the kVA limit (as in Part 2).
* Battery ageing is an additive cycle + calendar estimate, not a cell model.
* No net-metering or export revenue is assumed (zero-export design).

**Not built**
* The Simscape Electrical network model (`microgrid_model.slx`). `matlab/` has parameter loading, an averaged energy check and a builder script for a simple averaged Simulink model; none of it was run in the authoring environment (no MATLAB).
* The 35–50 page report: `reports/Technical_Design_Report.pdf` is a shorter report assembled from these documents.
* AutoCAD-checked drawings: DXF files are generated programmatically; open them in AutoCAD or LibreCAD and review before use.

**Safety.** This is a digital engineering study. Physical implementation needs site verification, DISCOM approval, fire-safety review, manufacturer data and qualified supervision.


# Drawings

Eight drawings are in the `drawings/` folder (DXF, PDF, PNG): MG-EL-SLD-001 complete SLD, MG-EL-SLD-002 PV distribution, MG-EL-SLD-003 BESS and PCS, MG-PV-LAYOUT-001 rooftop arrangement, MG-BESS-LAYOUT-001 battery layout, MG-CTRL-001 control architecture, MG-COMM-001 communication network, MG-PROT-001 protection and interlocking.

![MG-EL-SLD-001](../drawings/MG-EL-SLD-001.png)

![MG-PV-LAYOUT-001](../drawings/MG-PV-LAYOUT-001.png)


# Conclusion

The PV array is a strong investment; the battery, at assumed 2026 prices and the assumed Delhi tariff, is a resilience asset that does not repay itself through bills. The comparison of the two EMS versions shows that forecast-aware optimisation is needed to realise any demand-charge benefit. The next steps are real weather and tariff data, a forecast-error study, and the Simscape Electrical model for islanding and re-synchronisation.
