# Delhi historical replay and controller experiments

Run from the repository root with Python 3.11+ and requirements.txt installed. Results are included. The previous run_all.py, workbook, dashboard and reports remain the synthetic baseline. This update is independent and supersedes the baseline for weather and tariff comparisons. No revised investment forecast is claimed.

    python study/replay.py
    python study/forecast.py
    python study/value.py
    python study/stress.py
    python matlab/archive/switching/bridge.py
    python study/plots.py
    python -m pytest -q

## Data and accounting
NASA POWER Project, NASA Langley Research Center, MERRA2 and SYN1DEG. [Exact hourly query](https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_SW_DWN,ALLSKY_SFC_SW_DIFF,ALLSKY_SFC_SW_DNI,T2M&community=RE&longitude=77.21&latitude=28.61&start=20241231&end=20251231&format=JSON&time-standard=UTC). Raw response nasa.json includes one padding day. Treat hourly irradiance totals in Wh/m² as hourly mean W/m², hold each value for four quarters, convert UTC to IST, trim local 2025, map month/day to 2026. No synthetic subhourly weather. Satellite/reanalysis grid data cannot capture rooftop shading or fast cloud ramps. Office and EV sessions remain simulated. DLM reserves 1 kW and 0.01 kVA margin in every case. Dispatch columns use kW, kvar, fractional end SOC, positive BESS for discharge. Zero SOC in no-storage columns is a placeholder.

[BRPL tariff listing](https://www.bsesdelhi.com/web/brpl/currently-applicable-tariff-schedule) points to [DERC FY 2021–22 schedule, pp. 348–350](https://www.derc.gov.in/sites/default/files/BRPL%20%20FY%202021-22.pdf). [Supply Code definitions 16 and 40](https://www.bsesdelhi.com/documents/55701/92591/Regulations%2B-%2B07.07.2017.pdf/1119f053-b12d-28fe-bb44-1af5ff3cc968). Assumed one BRPL non-domestic meter above 3 kVA, 11 kV supply, 200 kVA contract. Private EV charging on same account. INR 8.50/kVAh times 0.97 for supply voltage. May–September IST 14–17 and 22–01 multiply by 1.20, 04–10 by 0.80. Monthly INR 250 × max(contract,MD) plus 30% on excess fixed charge. Estimate MD by maximum of aligned 30-minute mean apparent power, ignoring transformer losses. Actual meter integration and billing dates may differ. [Variable power adjustments](https://www.bsesdelhi.com/web/brpl/fuel-power-purchase-adjustment-charges), other surcharges, pension, duty, taxes and incentives excluded. Verify distributor, voltage, sanctioned demand, EV metering and billing adjustments against a site invoice before using these as site costs.

S0 office + EV, S1 adds PV, S2 adds rule BESS, S3 instead uses monthly perfect-forecast LP with inherited wear cost, 17 tangent approximation to apparent power and exact ex-post billing. kVA constraint uses exact real headroom with fixed kvar. The LP discourages billed demand above contract, without targeting the lowest peak. Approximation can let small excesses through. All storage scenarios include a 1 kW auxiliary draw. S2 carries 80 kWh more stored energy at year end than S3. Wear affects scheduling only. No export credit.

## Forecast sensitivity
trials.csv contains 62 annual runs. This is a distinct daily peak controller, not a confidence interval for S3. At 06–20 local time bisection finds a feasible target at or above 175 kVA, up to 100 kW, 76.8 kWh AC. Apply scheduled discharge capped at actual positive net load. Restore from 20–24 within live 210 kVA headroom. SOC 50–90%, 96% each way. Independent Gaussian daily proportional errors on load (P and Q together) and PV, clipped at zero and PV capped at 60 kW. Seeds 0–19 paired across scales. Persistence uses seven-day lag load and one-day lag PV with perfect warm-up. MAE in kW, p95 across annual peaks. Weather and realised loads held fixed. The noisy scenarios are stress tests, not trained forecast performance.

See ../matlab/archive/switching/README.md for converter instructions. plots.py regenerates the graphics with commentary specific to this snapshot. Revise text if inputs change.
