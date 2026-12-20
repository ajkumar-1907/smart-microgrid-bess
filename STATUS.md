# Current results and evidence limits

This is a simulation portfolio. Site design, protection coordination, equipment selection and commissioning remain open. Use this page when earlier reports disagree.

## Which results can readers check?

| Study | Evidence available | Remaining gap |
|---|---|---|
| Annual and forecast studies | [Inputs and methods](study/README.md), Python, quarter-hour replay, 62 forecast trials | Site load, tariff year and actual bills |
| V2 feedback | Original model, [corrected audit](V2_REVIEW.md), separate V2_Logs.zip | Rerunning Simscape requires MATLAB |
| V3 / V3.1 switching | [V3.1 models and comparison logs](matlab/evidence/v31) and [12 recomputed rows](docs/evidence/recomputed.csv) | V3, other V3.1 cases and refinement still lack raw evidence. |
| Stress screens | [Balanced grid](study/stress.csv), [averaged LCL](matlab/current/v31/mixed_load.csv) | Switching-level reruns with non-ideal sources and measured load dynamics |

[MATLAB evidence export and verification](matlab/README.md) covers all four comparison logs. Python reproduced the event statistics. No Simulink rerun was performed during this review. The revised controller source has not been run in MATLAB. Early reports, workbook, dashboard and run_all.py describe the synthetic benchmark.

## What changed at transfer?

The three 40 ms event windows begin at 80, 120 and 180 ms. Across those windows the instantaneous magnitude spent 1.587 ms outside 373.5–456.5 V with original control and 1.407 ms with revised control. Both reached 3.39 V at opening. Sharing load beforehand cut the total to 0.885 ms, with an abrupt removal peak of 613.32 V. **Case 32 changed the test** by also ramping 20 kW over 5 ms. Only this combination produced 0 ms outside the band. All four trailing one-cycle RMS screens stayed in band. These are project thresholds.

Case 4 blocked gates at 140 ms and commanded an ideal standby source at 180 ms. Refined time below 90% was 40.931 ms. Final AB RMS was 411.08 V. The gap interrupts supply. No engine startup was simulated.

## Two independent Python stress screens

- [Averaged island](matlab/current/v31/envelope.py). With 30% constant P/Q and 70% impedance at nominal voltage, abrupt addition reached 238.43 V and removal reached 786.40 V. [All-impedance equivalents](matlab/current/v31/averaged_check.csv) were 278.23 and 614.39 V. With pre-dispatch and ramping the mixed case stayed between 402.19 and 426.00 V. Below 0.8 pu the P/Q share transitions to impedance. The balanced model starts at 425 V with idealized equilibrium, omits PWM, PLL and battery dynamics, and uses a 1 µs step. Treat the extremes as sensitivity indicators.
- [Grid-connected steady state](study/stress.py). At the same cloudy EV command, adding 0.05 pu upstream impedance to 0.045 pu transformer impedance (315 kVA, 433 V, assumed X/R of 5) reduced the constant-P/Q bus from 425.55 to 416.67 V. Source demand rose from 196.28 to 200.46 kVA. The legacy command buffer of 210 × (415/433)² assumes power scales with voltage squared. The planning limit stays at 210 kVA. A constant-P/Q controller needs measured demand feedback. Neither test includes motors or verifies abrupt rejection in the switching plant.

## Economics in nominal rupees

**Unverified against a site bill.** The [historical reference](study/README.md) uses NASA POWER 2025 weather on a simulated 2026 demand calendar and BRPL FY 2021–22 tariff assumptions. No current tariff claim is made.

| Scenario | Annual reference subtotal | 20-year NPV at 10% |
|---|---:|---:|
| Office plus EV | ₹57,72,134 | Baseline |
| Add PV | ₹51,06,834 | +₹30.38 lakh vs baseline |
| PV plus rule battery, settled | ₹51,68,002 | −₹73.09 lakh incremental vs PV |
| PV plus LP battery | ₹51,64,032 | −₹72.67 lakh incremental vs PV |

PV plus LP storage has a combined NPV of −₹42.29 lakh. The LP battery adds ₹57,198 per year to the PV subtotal. Continuous 1 kW auxiliaries consume 8.76 MWh/year. The case for storage depends on the value of backup, which has no financial credit here.

[Settlement](study/value.py) discharges S2’s extra 80 kWh into positive demand in eligible final-day slots, latest first, at 96% efficiency. Delivering 76.8 kWh lowers the subtotal by ₹393 and matches the 50% terminal SOC. This is a retrospective adjustment. The inherited LP tangent constraints, curtailment bounds, AC wear proxy and simplified outage model still need review.

The separate [forecast experiment](study/forecast.csv) moved mean annual peak from 175.0 to 196.0 kVA at 10% noise. Mean subtotal rose from ₹51,68,280 to ₹51,70,395, a ₹2,114 change before rounding (0.041%). The 200 kVA contract floor limits the demand-charge effect.

[Cash flows](study/cashflows.csv) use ₹29.92 lakh PV and ₹53.50 lakh incremental storage capital, 3% savings escalation, 0.5% annual PV degradation, ₹800/kWp PV maintenance and 1.5% pack maintenance escalating 4% annually. Replacements cost 60% of PCS in year 10 and 55% of pack in year 12. No storage fade, residual value, taxes or financing are modeled. [Sensitivity at 8%, 10% and 12%](study/valuation.csv) holds dispatch fixed.
