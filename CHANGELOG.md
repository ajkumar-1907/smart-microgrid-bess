# Changelog

## 0.1.0
- Design basis reconciled with Parts 1 and 2 (169.6 kVA non-EV baseline, 415 V, 210 kVA design limit).
- Annual 15-minute simulation (35,040 intervals): scenarios S0-S3, rule-based and LP optimisation EMS.
- 16-sheet Excel workbook, 8 drawings (DXF/PDF/PNG), Streamlit dashboard, 28 automated tests, GitHub Actions.
- Techno-economic analysis, battery-size and assumption sensitivities.

## Dynamic extension
- Added reduced-order dynamic scenarios, traces, plots and five regression tests.
- Added untested MATLAB trace replay builder and independent review.

## Retrospective milestones
- V1 introduced MATLAB scenario checks and Simscape replay.
- V2 introduced voltage feedback, synchronism checks and a corrected demand audit.
- The historical replay added NASA POWER data, reference billing and forecast sensitivity.
- The bridge study tested bidirectional switching and dead-time correction.
- V3 integrated six explicitly modelled IGBTs and the LCL circuit. The DG test triggered a numerical investigation.
- V3.1 compared voltage control, battery load sharing and controlled load changes. Two cases received step and tolerance checks.

See [the full journey](JOURNEY.md) for evidence and limitations.
