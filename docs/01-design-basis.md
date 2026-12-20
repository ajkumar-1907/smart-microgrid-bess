> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 01 Design basis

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
