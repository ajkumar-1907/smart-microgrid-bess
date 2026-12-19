# Smart microgrid for a Delhi office building

**Anuj Kumar · Electrical Engineering · Delhi Technological University**

I started by sizing the electrical supply for a G+2 office. Adding six EV chargers raised a question that the load schedule could only partly answer. When a cloud cuts solar output or the utility trips, which loads can the building keep running?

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
| What if forecasts are wrong? | With 10% daily noise, mean annual peak rose from 175.0 to 196.0 kVA across 20 trials. | [62 daily-controller trials](study/forecast.csv) |
| What if solar drops 90%? | V3.1 reduced the EV command from 75.031 to 28.584 kW. | [Controller](matlab/v31/control_v31.m) |
| Can the PCS reverse power? | At −30 kW commanded, the measured window averaged −29.992 kW. | [Regression measurements](docs/evidence/regression.csv) |
| How did it handle a battery outage? | The simulated diesel source restored 411.08 V AB RMS after a commanded 40 ms delay. The bus lost supply during the gap. | [Solver comparison](docs/evidence/refinement.csv) |

The annual study uses NASA POWER 2025 weather on a simulated 2026 demand calendar and a BRPL tariff scenario. The [assumptions and exclusions](study/README.md) matter. The 40 ms transfer represents standby source switching, not an engine cold start. These are simulation results. Hardware, billing and grid-code compliance remain unverified.

## Run the models

**Python 3.11+** from the repository root, preferably in a fresh virtual environment.

~~~bash
python -m pip install -r requirements.txt
python -m pytest -q
python matlab/v2/verify_v2.py
python study/replay.py
python study/forecast.py
~~~

The audit reads four supplied V2 logs. Replays replace derived CSVs in the working copy. The original run_all.py, dashboard, workbook and [early report](reports/Technical_Design_Report.pdf) retain the synthetic benchmark. Use [study](study/README.md) for revised energy costs.

**MATLAB R2026b with Simulink and Simscape** from the repository root.

~~~matlab
cd matlab/v31
S = run_v31(9)
E = compare_v31([12 2 22 32])
R1 = run_v31(1)
R3 = run_v31(3)
R4 = run_v31(4)
C = refine_v31([32 4])
~~~

The first call builds the library and model in a writable directory. [V3.1 instructions](matlab/v31/README.md) describe the solver and outputs. The original V2 SLX is included. V3 and V3.1 use builders, with reported local measurements preserved separately.

## Explore the engineering record

- [Journey and debugging notes](JOURNEY.md) · [Interview questions](docs/defence.md)
- [Annual design review](reports/Microgrid_Engineering_Review.pdf) · [Weather and forecast study](study/Microgrid_Update.pdf)
- [V1 network](matlab/v1) · [V2 feedback audit](V2_REVIEW.md) · [Standalone bridge](matlab/switching) · [V3 circuit](matlab/v3) · [V3.1 controller](matlab/v31)
- [Eight original drawings](drawings) · [Design basis](docs/01-design-basis.md) · [MIT license](LICENSE)
