# From a building load schedule to a switching microgrid

[Back to the project](README.md) · [Results brief](reports/Microgrid_Journey.pdf)

I built this project in stages because each model left a question unanswered. This is a retrospective engineering log. The repository was assembled from saved milestones, simulation outputs and test records. Its packaging commits do not reconstruct historical development dates.

## 01 · Where I started

My [G+2 electrical design](https://github.com/ajkumar-1907/building-electrical-design-g2) started with an 11 kV supply, a 315 kVA transformer and a 415 V distribution bus. The 433 V marking is the transformer secondary at no load. The planning limit of 210 kVA leaves headroom within the nameplate rating.

The first mistake I needed to avoid was double counting. The 182 kVA schedule already included feeder F09 for two future chargers. When I added the [dedicated EV board](https://github.com/ajkumar-1907/ev-charging-design), I removed that allowance. The revised non-EV baseline was 149.51 kW and 80.13 kvar after diversity, or 169.6 kVA. The six chargers added up to 94.03 kW of input capacity. I used reactive as well as active power to determine available charging headroom.

![Functional drawing of the simulated installation](docs/images/architecture.png)

## 02 · Did the battery make economic sense?

I simulated 35,040 quarter-hours with four designs. The original [synthetic benchmark](results/scenario_comparison.csv) suggested 110.7 MWh of solar output and an 18.5% bill reduction. It also showed why a peak reduction alone can be misleading. The battery consumes auxiliary power throughout the year, including hours when it does no useful shifting.

I replaced synthetic weather with [NASA POWER hourly data](study/README.md) and applied a reference commercial tariff in kVAh, accounting for contract demand, time of day and the assumed 11 kV rebate. I retained synthetic occupancy and charging sessions. The revised PV output was 92.46 MWh. The cost comparison changed with both the weather and the billing model.

| Historical-weather experiment | Peak 30 min kVA | Annual reference subtotal |
|---|---:|---:|
| Office + EV | 209.09 | ₹57.72 lakh |
| Add solar | 203.45 | ₹51.07 lakh |
| Add rule-based storage | 189.53 | ₹51.68 lakh |
| Add optimised storage instead | 200.20 | ₹51.64 lakh |

Solar saved about ₹6.65 lakh in the model. Storage increased the subtotal even before capital costs. The rule case ended with 80 kWh more stored energy than the LP case. The assumed 200 kVA contract floor also limits what shaving below 200 kVA can save. I would value resilience separately before choosing a battery size. The original NPV figures use older assumptions.

I then [stressed a separate daily scheduling rule](study/trials.csv). With perfect information its annual peak was 175.0 kVA. With 10% daily input noise it averaged 196.0 kVA. Prior-week demand and prior-day PV persistence produced 204.38 kVA. These trials measure sensitivity under one realised year.

## 03 · From quarter-hours to microseconds

Quarter-hour energy balance cannot show what a breaker does in a millisecond. I added [reduced-order dynamic scenarios](docs/09-dynamic-model.md), then nine [V1 MATLAB cases](matlab/archive/v1/run_microgrid.m). An early dispatch row had ten values for fourteen allocated columns. The next obstacle was the workspace source configuration at the last sample. Fixing the signal layout and sample holding got the replay running. The voltage comparison established consistency with the replay inputs. I still needed an independent feedback loop.

In [V2](V2_REVIEW.md), measured bus voltage fed a supervisor every 100 µs. The utility returned at 10 s. The breaker closed at 11.3612 s after a continuous 250 ms synchronism check. A separate 0.6 Hz mismatch kept it open. A review also caught an early phase-reference error in Case 2. Recomputing primary demand changed the peak from 204.015 to 206.000 kVA. I kept the [original logs in a separate V2_Logs.zip archive](matlab/README.md) and [audit](matlab/archive/v2/audit_summary.csv).

## 04 · Why I built a separate converter first

I tested the [six-gate bridge](matlab/archive/switching) against a stiff bus before putting it into the microgrid. At 61 kW demand, dead-time compensation raised the simulated mean from 58.35 to 60.76 kW. Python, MATLAB and the Simulink function block agreed to displayed precision. They implemented the same equations. That motivated a second electrical representation.

In [V3](matlab/archive/v3), six explicit IGBT components, six diodes, a 5 mF DC link and a damped LCL filter replaced the averaged converter. I sampled at 1 µs for 10 kHz PWM with 2 µs dead time. The first compile failed because a 12×1 feedback vector met a 1×12 delay initial condition. Changing the initial state to a column fixed the interface.

## 05 · The run that produced an impossible current

The most informative failure occurred at **180.002 ms**, two microseconds after the diesel command. All three phase currents jumped to roughly −5.1 × 10²² A. The computed SOC left its physical range. I rejected the run and kept the [diagnostic scripts](matlab/archive/v3/diagnostics).

| Attempt | Observation | Decision |
|---|---|---|
| Fixed-step ode14x | Divergence at source connection | Isolate Case 4 and preserve the failed log locally |
| ode23tb | Converter inputs lacked required derivatives | Move to an implicit solver |
| ode15s and ode23t | Repeated zero crossings at D6 and D4 | Inspect the diode threshold |
| Smoothed diode branch | Initialization failed near time zero | Retire this experiment |
| Original diodes, ode15s and adaptive zero crossings | Transfer completed with warnings and no unintended latch | Repeat with tighter settings |

![V3 simulation showing the supply interruption and restoration](docs/images/transfer-v3.webp)

The grey markers show gate blocking at 140 ms and standby connection at 180 ms. The gap matters. This run demonstrates restoration after an interruption. It does not establish uninterrupted backup or a physical diesel engine start. The solver experiment resolved the observed divergence without proving a unique root cause.

## 06 · What actually removed the spikes?

The earlier V3 run reached 3.245 and 614.892 V instantaneous magnitude. To avoid comparing different solvers, I reran the baseline as Case 12 with the same adaptive settings as V3.1. The new baseline extrema were 3.389 and 615.06 V.

![Event-window extrema and cumulative excursion times](docs/images/experiments.png)

| Case | Grid opens at 80 ms, minimum V | Add 20 kW at 120 ms, minimum V | Remove 20 kW at 180 ms, maximum V | Total outside ±10% |
|---|---:|---:|---:|---:|
| 12 · Original control | 3.39 | 275.26 | 615.06 | 1.587 ms |
| 2 · New controller, idle | 3.39 | 278.74 | 613.38 | 1.407 ms |
| 22 · Share critical load | 400.65 | 279.75 | 613.32 | 0.885 ms |
| 32 · Also ramp flexible load | 400.65 | 399.09 | 429.58 | 0 ms |

First, I changed the voltage loop, anti-windup, virtual resistance and filter damping. Settling after disconnection improved from 4.569 to 0.621 ms, yet the minimum stayed at 3.39 V. Next, supplying the critical share before the outage and blending the voltage command avoided that collapse at the cost of grid-connected battery discharge.

The abrupt load changes still produced spikes. In this model, removing 20 kW from 61 kW makes the effective impedance jump by 61/41. Filter current cannot change instantaneously. A first estimate gives 415 × 61/41 ≈ 617 V, close to the observed peak. I spread only the flexible-load change over 5 ms and left the grid loss abrupt.

![V3.1 managed-load run from MATLAB](docs/images/case32.webp)

Case 32 stayed within ±5% of 415 V in the three evaluated windows. All four cases stayed inside ±10% on the trailing one-cycle RMS test. The distinction between RMS and instantaneous magnitude explains why checking only one of them would miss part of the story.

## 07 · How I checked the final version

I reran bidirectional operation, solar disturbance and standby transfer. At a 61 kW and 12 kvar command, the converter averaged 60.997 kW and 11.995 kvar. A 90% PV reference drop reduced the EV command by 61.90%. I measured the commands separately from delivered energy. Case 4 restored 411.0799 V in the regression run.

I then changed the maximum integration step from 1 to 0.5 µs and relative tolerance from 10⁻⁴ to 2 × 10⁻⁵. The controller stayed at 1 µs. In the separate [refinement runs](docs/evidence/refinement.csv), final AB RMS changed by 0.002082 V for Case 32 and 0.00000984 V for Case 4. Both peak-current changes were below 0.01 A. The refined run measured 40.931 ms below 90% in Case 4, including the commanded outage.

## 08 · Checking the original waveforms

I exported the four comparison traces, the model, its library and the matching controller. A [Python check](matlab/current/v31/verify_evidence.py) reconstructed the three line voltages and the phase-voltage norm from 960,000 samples. [All twelve windows](docs/evidence/recomputed.csv) agree with the earlier display table within rounding. The abrupt removal peak in Case 22 was 613.32 V. The ramp in Case 32 changed that peak to 429.58 V. This verifies the reported comparison while leaving uncontrolled load rejection open.

## 09 · What I would test next

1. Compare the annual cost of continuous load sharing with a reserve-only policy. The annual LP does not simulate the V3.1 pre-dispatch strategy.
2. Test abrupt rejection with measured motor and power-electronic load models. Some equipment cannot accept a 5 ms ramp.
3. Model generator dynamics and protection coordination, then compare against hardware-in-the-loop measurements.
4. Replace the remaining synthetic EV sessions and tariff assumptions with site records.

[Reproduce the study](README.md#run-the-models) · [Measurement definitions](docs/evidence/README.md)
