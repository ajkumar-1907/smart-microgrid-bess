> Restore V2_Logs.zip using the [audit instructions](matlab/README.md) before running the log checks.

> This report predates V3.1. Its annual metrics use synthetic data. See [current results](README.md).

# Smart microgrid for a G+2 commercial office in Delhi
**December update** — [Historical weather, BRPL rates and forecast tests](study/README.md) · [Results PDF](study/Microgrid_Update.pdf) · [Switching model](matlab/archive/switching/README.md). Earlier annual results below use synthetic weather and placeholder tariffs.


How much EV charging can a 315 kVA transformer support when solar output suddenly falls? This study connects [the building design](https://github.com/ajkumar-1907/building-electrical-design-g2) and [the EV distribution board](https://github.com/ajkumar-1907/ev-charging-design) to a 74.8 kWp array and 200 kWh battery.

[Engineering review and simulation atlas](reports/Microgrid_Engineering_Review.pdf) · [Simscape model](matlab/archive/v2/G2_V2_Feedback.slx) · [Numerical audit](matlab/archive/v2/audit_summary.csv)

![Demand during cloud cover](matlab/archive/v2/graphs/Case_4_Demand.png)

## Closed-loop results

The 100 microsecond controller uses measured voltage feedback. The four independent runs cover 18 seconds each. The nominal EV input is capped at 94.03 kW. Actual load depends on voltage.

| Case | Outcome | Reviewed primary peak |
|---|---|---|
| Island and reconnect | Returned at 11.3612 s after 250 ms continuous dwell | 206.000 kVA |
| 0.6 Hz mismatch | Breaker stayed open after islanding | 206.000 kVA |
| Forced PCS fault | 3 seconds without supply before diesel takeover | 206.000 kVA |
| Cloud cover | EV reference fell from 75.961 to 28.584 kW | 206.183 kVA |

Case 2 originally reported 204.015 kVA because its phase reference included slip before grid return. The postprocessor corrects this error. The original logs and generated model remain unchanged. All 11 samples outside the diagnostic band of 49.5–50.5 Hz occurred one sample after changes in loading or source. Examine [raw events](matlab/archive/v2/frequency_events.csv) before interpreting instantaneous phase differences.

## Reproduce

From the repository root with Python 3.11 and a clean virtual environment, run

~~~sh
python -m pip install -r requirements.txt
python -m pytest -q
python matlab/archive/v2/verify_v2.py
~~~

The 33 original Python tests cover the annual and reduced-order code. The separate V2 audit reads 720,000 recorded samples and checks switching, demand, SOC and source exclusivity. To regenerate the annual scenarios on a working copy, run python run_all.py. This replaces prior outputs.

In MATLAB R2026b with Simulink and Simscape, open matlab/archive/v2 as Current Folder. Use review_demand for corrected tables in reviewed/. Use run_v2(0) in a working copy for simulations, then export_v2 for the plots. Reruns replace original outputs. Editing supervisor.m alone does not change the saved model. Rebuild the model and library in a fresh copy after source changes.

## Study layers

- matlab/archive/v1 contains the first network builder and corrected MATLAB source. Its locally generated SLX and plot collection were not included in the V2 upload.
- matlab/archive/v2 contains the supplied feedback model, library, original graphs and audit summaries. Raw MATs and CSVs are in V2_Logs.zip. The averaged network omits detailed semiconductor switching and magnetic transients.
- src, data, config and results support the annual 35,040-interval study. The supplied optimiser uses perfect forecasts. Solar reduces the modelled bill by 18.51%. Incremental battery savings are INR 7,896 per year before maintenance under assumed tariffs. The ideal full-charge backup estimate falls from 3.36 to 3.28 hours including 1 kW auxiliaries.
- calcs and drawings contain preliminary engineering files. The original reports and annual snapshot predate the feedback study. Use the new engineering review for corrected results.

No hardware, grid compliance or investment validation is claimed. Verify site data, equipment and utility requirements independently.
