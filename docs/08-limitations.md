> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 08 Limitations and open items

**Data**
* Weather is synthetic. Load PVGIS / NASA POWER hourly data for Delhi and rerun `run_all.py`.
* Building load is Part 2's profile plus a weather model, not metered data.
* Tariff structure follows the DERC time-of-day pattern but the rates and hours are assumed. Costs are indicative, not quotes.

**Modelling**
* V2 EMS uses perfect foresight (upper bound). No forecast-error study yet.
* The EV DLM only sees the building load (as in Part 2), not PV or the battery; a microgrid-aware DLM could admit more EV power at the same grid limit.
* 621 of 2,937 EV sessions (21%) find no free bay under the synthetic arrival pattern; delivered energy for accepted sessions is 96.2%, not 100%. Both come from the session generator, not from the DLM design, and should be replaced with real usage data.
* Reactive power: PCS and PV run at unity power factor; the APFC is not credited in the kVA limit (as in Part 2).
* Battery ageing is an additive cycle + calendar estimate, not a cell model.
* No net-metering or export revenue is assumed (zero-export design).

**Limitations of this early snapshot**
* The [later V3.1 network](../matlab/current/v31/) supersedes this early MATLAB plan. `matlab/` has parameter loading, an averaged energy check and a builder script for a simple averaged Simulink model; none of it was run in the authoring environment (no MATLAB).
* The 35–50 page report: `reports/Technical_Design_Report.pdf` is a shorter report assembled from these documents.
* AutoCAD-checked drawings: DXF files are generated programmatically; open them in AutoCAD or LibreCAD and review before use.

**Safety.** This is a digital engineering study. Physical implementation needs site verification, DISCOM approval, fire-safety review, manufacturer data and qualified supervision.
