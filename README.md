# Smart Microgrid & BESS for a Delhi office

[![Release v3.1.0](docs/overview/version.svg)](https://github.com/ajkumar-1907/smart-microgrid-bess/releases/tag/v3.1.0) [![MATLAB R2026b](docs/overview/matlab.svg)](matlab/README.md) [![Python 3.11+](docs/overview/python.svg)](requirements.txt) [![45 tests at V3.1](docs/overview/tests.svg)](https://github.com/ajkumar-1907/smart-microgrid-bess/actions/workflows/tests.yml) [![MIT license](docs/overview/license.svg)](LICENSE)

I designed the electrical supply for a G+2 office in Delhi, then added six EV chargers, **74.8 kWp of rooftop solar** and a **200 kWh battery**. The question that drove the switching study was simple. What happens to the 415 V bus in the first millisecond after the grid disconnects?

[![System overview showing the grid, battery converter, loads and feedback path](docs/overview/plant.png)](matlab/evidence/v31/G2_V31_Switching.slx)

**[Explore the model](#simulink-model)** · **[Verify the results](#run-the-models)** · **[Read the project journey](JOURNEY.md)** · **[View the engineering brief](reports/Microgrid_Journey.pdf)**

> **Simulation study.** The bus passed a one-cycle RMS check even when instantaneous magnitude fell to **3.39 V**. Sharing the load before disconnection prevented that dip. Sudden load rejection remains open.

## Switching results

I changed one condition at a time. The breaker opened at 80 ms. A 20 kW load came on at 120 ms and dropped out at 180 ms. The last case changed how quickly that load switched.

| Case | Change from previous case | Minimum | Maximum | Outside ±10% |
|---|---|---:|---:|---:|
| 12 | Original controller, battery idle | 3.39 V | 615.06 V | 1.587 ms |
| 2 | Revised controller | 3.39 V | 613.38 V | 1.407 ms |
| 22 | Battery already sharing load | 279.75 V | 613.32 V | 0.885 ms |
| 32 | Flexible load ramps over 5 ms | 399.09 V | 429.58 V | **0.000 ms** |

The table uses instantaneous bus magnitude across three 40 ms windows per case. **Case 32 requires prior battery discharge and a controllable load.** The ±10% band is a project criterion. [Inspect all 12 windows](docs/evidence/recomputed.csv) · [Compare cases graphically](docs/images/experiments.png)

### Why the RMS check missed the dip

A 20 ms rolling measurement still contains pre-outage voltage immediately after disconnection. The upper trace shows how quickly the bus changed while the lower trace averaged over that event.

![Instantaneous voltage and trailing AB RMS for idle and load-sharing cases](docs/overview/transfer.png)

### What changed when the load switched

The battery was already supplying power in both runs. Removing the load abruptly produced a **613.32 V** peak. Ramping it over 5 ms kept the peak at **429.58 V**. The shaded band spans 373.5 to 456.5 V.

![Measured response when a 20 kW load was added and removed, comparing abrupt and ramped commands](docs/overview/rejection.png)

[Original MATLAB figure](docs/images/case32.webp) · [Raw comparison logs](matlab/evidence/v31) · [Measurement definitions](docs/evidence/README.md)

## Simulink model

The 11 kV utility feeds a 315 kVA transformer and the point of common coupling (PCC). The battery connects through a 5 mF DC link, a six-IGBT bridge and a damped LCL filter. The controller samples feedback every **1 µs** and generates **10 kHz PWM**.

[![Top-level model layout with the controller at left, converter below and three-phase network at right](docs/overview/layout.png)](docs/overview/layout.png)

*Redrawn from the 47 top-level blocks and connections in the exported V3.1 model. Select the diagram to zoom.*

[Simulink model](matlab/evidence/v31/G2_V31_Switching.slx) · [Simscape library](matlab/evidence/v31/g2v31_lib.slx) · [Embedded controller source](matlab/evidence/v31/control_v31.m) · [Single-line drawing](drawings/MG-EL-SLD-001.pdf)

### Source transfer during a converter fault

![Case 4 sequence from grid supply through battery operation and a supply gap to standby power](docs/overview/sequence.svg)

In Case 4, gate blocking interrupted supply. The ideal standby source restored **411.08 V AB RMS** after a commanded 40 ms gap. The model assumes the source is ready. It does not simulate an engine cold start.

| Additional test | Recorded result |
|---|---|
| Power reversal | −29.992 kW average for a −30 kW command |
| Solar output falls 90% | EV charging command falls from 75.031 to 28.584 kW |
| Solver refinement, Case 4 | Final AB RMS changes by less than 0.00001 V |

These results come from [recorded MATLAB summaries](docs/evidence/regression.csv) and [solver comparisons](docs/evidence/refinement.csv). The four raw waveform files cover the islanding comparison above.

## Annual energy and cost

The annual study uses 35,040 quarter-hour intervals. In this Sunday example, the optimizer charges the battery around midday and discharges it late in the evening. The upper panel shows the resulting grid import.

![PV output, building demand, grid import and battery dispatch on 7 June](docs/overview/dispatch.png)

| Scenario | Annual grid import | Annual subtotal |
|---|---:|---:|
| Office and EV charging | 554.14 MWh | ₹57.72 lakh |
| Add rooftop PV | 461.76 MWh | ₹51.07 lakh |
| Add storage with optimized dispatch | 470.48 MWh | ₹51.64 lakh |

**Solar reduced the annual subtotal by ₹6.65 lakh.** Storage added ₹57,198 relative to solar alone. At a 10% discount rate over 20 years, PV returned a modeled NPV of +₹30.38 lakh and incremental storage −₹72.67 lakh. The model assigns no monetary value to backup power.

In a separate forecast study, 10% noise raised the mean annual peak from 175.0 to 196.0 kVA across 20 trials. The annual subtotal rose by only ₹2,114 because the 200 kVA contract floor limited changes in demand charges.

> The replay uses 2025 NASA POWER weather, simulated 2026 demand and BRPL FY 2021–22 reference rates. The estimates exclude several bill components and have not been checked against a site invoice.

[Annual cases](study/cases.csv) · [Dispatch data](study/dispatch.csv.gz) · [Forecast trials](study/forecast.csv) · [Cash flows](study/cashflows.csv) · [Tariff assumptions](study/README.md)

## Run the models

### Verify the archived results with Python

From the repository root, use Python 3.11 or later. MATLAB is optional for these checks.

```bash
python -m pip install -r requirements.txt
python matlab/current/v31/verify_evidence.py
python -m pytest -q
```

The verifier checks the archived files and embedded controller, then recomputes the 12 event windows from **960,000 samples**. The V3.1 test run passed 45 tests. Recalculating waveform statistics does not rerun the electrical plant.

### Run the exported model in MATLAB

Use MATLAB R2026b with Simulink and Simscape. Start a fresh session in a writable copy of the repository root.

```matlab
cd matlab/evidence/v31
S = run_v31(9);
E = compare_v31([12 2 22 32]);
```

The first command after changing folders runs a 5 ms startup check. The comparison runs four 240 ms cases. Use the [current builder](matlab/current/v31/README.md) in a separate session for the later controller refactor, which still awaits MATLAB regression testing.

<details>
<summary>Annual replay, stress tests and historical V2 logs</summary>

Run these from the repository root in a working copy. They regenerate derived files.

```bash
python study/replay.py
python study/forecast.py
python study/value.py
python study/stress.py
python matlab/current/v31/envelope.py
```

Download [V2_Logs.zip](https://github.com/ajkumar-1907/smart-microgrid-bess/releases/download/v3.1.0/V2_Logs.zip) and follow the [V2 audit instructions](matlab/README.md). The original dashboard, workbook and `run_all.py` retain the synthetic baseline.

</details>

## How the project evolved

| Stage | Engineering question | Files |
|---|---|---|
| Building + EV | How much charging can the supply support? | [Distribution design](https://github.com/ajkumar-1907/building-electrical-design-g2) · [EV design](https://github.com/ajkumar-1907/ev-charging-design) |
| Annual dispatch | When should the battery charge? | [Python models](src) · [Historical study](study) |
| V1 → V2 | Can the system island and reconnect? | [Network](matlab/archive/v1) · [Feedback audit](V2_REVIEW.md) |
| V3 → V3.1 | What happens within one switching event? | [Bridge](matlab/archive/switching) · [V3 circuit](matlab/archive/v3) · [V3.1 evidence](matlab/evidence/v31) |

### Problems found along the way

- **V2 demand calculation.** Correcting a phase-reference error changed Case 2 peak demand from 204.015 to 206.000 kVA.
- **V3 numerical failure.** The original transfer diverged at 180.002 ms. I rejected that result and compared solver settings before reporting recovery. [Debugging record](JOURNEY.md)
- **Open question.** A separate [averaged mixed-load test](matlab/current/v31/mixed_load.csv) reached 786.40 V on abrupt removal. The next switching study needs to test uncontrolled rejection, motor loads and non-ideal grid conditions.

## Project resources

[Current results and limits](STATUS.md) · [Electrical drawings](drawings) · [Design workbook](calcs/Microgrid_Design_Calcs.xlsx) · [Tests](tests) · [Technical Q&A](docs/defence.md)

**Anuj Kumar** · Electrical Engineering · Delhi Technological University · [MIT License](LICENSE)
