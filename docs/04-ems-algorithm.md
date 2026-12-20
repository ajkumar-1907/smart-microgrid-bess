> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 04 EMS algorithms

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
