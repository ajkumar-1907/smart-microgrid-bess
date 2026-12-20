> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# Smart Microgrid + BESS for a G+2 commercial building

Design, simulation and techno-economic optimisation of a commercial-building microgrid: **74.8 kWp rooftop PV, 200 kWh LiFePO₄ BESS (100 kW PCS), 94 kW EV charging, existing 315 kVA transformer and 320 kVA DG**, run for a full year at 15-minute resolution.

Part 3 of a series. It builds directly on:
* Part 1: [building-electrical-design-g2](https://github.com/ajkumar-1907/building-electrical-design-g2) (loads, cables, transformer, earthing)
* Part 2: [ev-charging-design](https://github.com/ajkumar-1907/ev-charging-design) (chargers, dynamic load management)

> **Status.** Design study. Weather is synthetic, tariff and prices are assumed, and this snapshot predates the Simscape models. See [docs/08-limitations.md](08-limitations.md). Not an installation-ready design.

## Headline results (S3 = PV + BESS, optimised EMS)
| | Value |
|---|---|
| PV energy | 110.7 MWh/yr (1,480 kWh/kWp), synthetic Delhi weather |
| Annual electricity cost vs building + EV only | **−18.6%** (almost all from PV) |
| Peak grid demand | 210.0 → **175.3 kVA (−16.5%)**; rule-based EMS only −4.8% |
| Backup | 3.36 h from 90% SOC; 1.44 h guaranteed at the 50% EMS reserve |
| Constraints | 0 SOC violations, 0 intervals above 210 kVA, 0 export, balance error 0 kW |
| PV economics | NPV +Rs 68.5 lakh, payback 3.0 y |
| **BESS economics** | **NPV −Rs 66.0 lakh: does not pay back on bill savings at the assumed tariff** |

The battery's value here is resilience and demand reduction, not energy arbitrage (Rs 3.6/kWh spread vs Rs 4.05/kWh wear cost). A smaller battery does not fix this: NPV falls with capacity across 50-300 kWh. Details in [docs/06-economic-analysis.md](06-economic-analysis.md).

![Scenarios](../results/figures/scenario_comparison.png)

## Run it
```bash
pip install -r requirements.txt
pytest -q                      # 28 tests, ~4 s
python run_all.py              # datasets, 4 scenarios, sweeps, figures (~4 min)
python -m src.build_workbook   # regenerate calcs/Microgrid_Design_Calcs.xlsx
python -m src.drawings         # regenerate drawings/
streamlit run dashboard/app.py
```

## Contents
| Path | What |
|---|---|
| `config/` | system and tariff parameters (YAML); tariff and costs are **assumed** |
| `src/` | PV, battery, EV DLM, two EMS versions, economics, resilience, data generation |
| `data/` | building load, EV sessions/demand, weather + PV, tariff (35,040 rows each) |
| `results/` | annual dispatch, scenario comparison, sweeps, economics, `summary.json`, figures |
| `calcs/Microgrid_Design_Calcs.xlsx` | 16-sheet workbook, live formulas |
| `drawings/` | MG-EL-SLD-001/002/003, MG-PV-LAYOUT-001, MG-BESS-LAYOUT-001, MG-CTRL-001, MG-COMM-001, MG-PROT-001 (DXF, PDF, PNG) |
| `docs/` | design basis, PV, BESS, EMS, protection, economics, validation, limitations |
| `matlab/` | parameter loader, averaged energy check, simple Simulink builder (not run in authoring environment) |
| `dashboard/` | Streamlit monitoring dashboard on simulated data |
| `tests/` | 28 pytest tests mapped to scenarios T01-T20 |

## Replacing the assumptions
1. Put a Delhi PVGIS or NASA POWER hourly file through `solar_model.load_pvgis_csv` (adapt the column names) and rerun.
2. Edit `config/tariff_parameters.yaml` with the current DERC/DISCOM schedule and vendor quotes.
3. Replace `data/building_load.csv` with metered data when available.

## References and standards
IEEE 2030.7/2030.8, IEEE 1547, IEC 61727/62116/62109/62619/62933/62477-1, IEC 60364, IS 732:2019, IS 3043:2018, IEC 61851, CEA Safety Regulations 2023. Referencing a standard does not establish compliance.

## License
MIT

## Dynamic extension (reduced-order)
Run `python run_dynamics.py` for islanding, load step, resynchronisation and battery fault traces. See [model assumptions and MATLAB status](09-dynamic-model.md). This is not a Simscape network or electrical transient validation. The original annual results and report are unchanged.
