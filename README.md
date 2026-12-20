# Smart microgrid for a Delhi office building

**Anuj Kumar · Electrical Engineering · Delhi Technological University**

I started by sizing the electrical supply for a G+2 office. Adding six EV chargers raised a question that the load schedule could only partly answer. When a cloud cuts solar output or the utility trips, which loads can the building keep running?

**[Current results and limitations](STATUS.md)** · [MATLAB starting point](matlab/README.md)

**[V3.1 waveform evidence](matlab/evidence/v31)** covers four cases and 960,000 samples. Python recomputed all [12 event windows](docs/evidence/recomputed.csv) from phase voltages and currents. Other switching summaries remain transcriptions. Case 32 required prior battery discharge and a 5 ms load ramp. Abrupt rejection remains unresolved.

[Read my engineering journey](JOURNEY.md) · [Open the results brief](reports/Microgrid_Journey.pdf) · [Inspect the MATLAB measurements](docs/evidence/README.md) · [Run the models](#run-the-models)

![Voltage excursions measured across four switching experiments](docs/images/experiments.png)

**The most useful result came from the two middle experiments.** The new controller shortened the disturbance but the voltage still collapsed when an idle battery took over. Sharing the critical load before the outage fixed that dip. A 5 ms ramp on the flexible 20 kW load addressed the later switching spikes. Sudden load rejection remains an open problem.

## Three connected projects

| Project | What I designed | What carried forward |
|---|---|---|
| [01 · Building distribution](https://github.com/ajkumar-1907/building-electrical-design-g2) | Supply, feeder sizing, earthing and distribution | 315 kVA transformer, 415 V bus, 210 kVA planning limit |
| [02 · EV charging](https://github.com/ajkumar-1907/ev-charging-design) | Four AC and two DC charging points with dynamic load management | 94.03 kW connected input, 169.6 kVA diversified non-EV baseline |
| 03 · This repository | Solar, battery dispatch, islanding and diesel transfer | 74.8 kWp PV, 60 kW PV inverter, 200 kWh storage and 100 kW PCS |

[System architecture](docs/images/architecture.png) · [Original single-line drawing](drawings/MG-EL-SLD-001.pdf) · [Design workbook](calcs/Microgrid_Design_Calcs.xlsx)

## What the simulations showed

| Question | Result | Evidence |
|---|---|---|
| What did solar save? | The annual reference subtotal fell from ₹57.72 to ₹51.07 lakh. The LP battery added ₹57,198 to the PV-only subtotal. | [Historical replay](study/cases.csv) |
| What if forecasts are wrong? | With 10% daily noise, mean annual peak rose from 175.0 to 196.0 kVA across 20 trials. The mean annual subtotal rose by ₹2,114 (0.041%). | [62 daily-controller trials](study/forecast.csv) |
| What if solar drops 90%? | V3.1 reduced the EV command from 75.031 to 28.584 kW. | [Controller](matlab/current/v31/control_v31.m) |
| Can the PCS reverse power? | At −30 kW commanded, the measured window averaged −29.992 kW. | [Regression measurements](docs/evidence/regression.csv) |
| How did it handle a battery outage? | The simulated diesel source restored 411.08 V AB RMS after a commanded 40 ms delay. The bus lost supply during the gap. | [Solver comparison](docs/evidence/refinement.csv) |

The annual study uses NASA POWER 2025 weather on a simulated 2026 demand calendar and a BRPL tariff scenario. The [assumptions and exclusions](study/README.md) matter. The 40 ms transfer represents standby source switching, not an engine cold start. These are simulation results. Hardware, billing and grid-code compliance remain unverified.

The [20-year reference valuation](STATUS.md) gives PV +₹30.38 lakh and incremental LP storage −₹72.67 lakh at 10%. This is unverified against a site bill. The [mixed-load screen](matlab/current/v31/mixed_load.csv) reached 786.40 V on abrupt removal in a simplified averaged model.

## Run the models

**Python 3.11+** from the repository root, preferably in a fresh virtual environment.

~~~bash
python -m pip install -r requirements.txt
python -m pytest -q
python matlab/current/v31/verify_evidence.py
python study/replay.py
python study/forecast.py
python study/value.py
python study/stress.py
python matlab/current/v31/envelope.py
~~~

For the optional V2 audit, [restore the separate V2_Logs.zip asset](matlab/README.md) first. Replays replace derived CSVs in the working copy. The original run_all.py, dashboard, workbook and [early report](reports/Technical_Design_Report.pdf) retain the synthetic benchmark. Use [study](study/README.md) for revised energy costs.

**MATLAB R2026b with Simulink and Simscape** from the repository root.

~~~matlab
cd matlab/current/v31
S = run_v31(9)
E = compare_v31([12 2 22 32])
R1 = run_v31(1)
R3 = run_v31(3)
R4 = run_v31(4)
C = refine_v31([32 4])
~~~

The first call builds the library and model in a writable directory. [V3.1 instructions](matlab/current/v31/README.md) describe the solver and outputs. For the exported model and its matching controller use [the evidence snapshot](matlab/evidence/v31) in a separate working copy. The current builder uses a later controller refactor that awaits MATLAB regression testing.

## Explore the engineering record

- [Journey and debugging notes](JOURNEY.md) · [Interview questions](docs/defence.md)
- [Annual design review](reports/Microgrid_Engineering_Review.pdf) · [Weather and forecast study](study/Microgrid_Update.pdf)
- [V1 network](matlab/archive/v1) · [V2 feedback audit](V2_REVIEW.md) · [Standalone bridge](matlab/archive/switching) · [V3 circuit](matlab/archive/v3) · [V3.1 controller](matlab/current/v31)
- [Eight original drawings](drawings) · [Design basis](docs/01-design-basis.md) · [MIT license](LICENSE)
