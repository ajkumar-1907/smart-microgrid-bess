# Evidence register

These are recorded simulation results from Anuj Kumar’s MATLAB R2026b runs. The repository includes V3/V3.1 builders and selected figures. The locally generated V3/V3.1 SLX and full MAT logs were unavailable when this edition was assembled. V2 includes the original SLX, library and logs.

- [events.csv](events.csv) was parsed from the displayed 12-row comparison. Each row covers the 40 ms starting at the command, with a one-sample feedback delay. The sum of three event windows excludes the gaps. RMS uses the preceding 20 ms of AB, BC and CA. Magnitude is the norm of the three instantaneous phase voltages. The ±10% thresholds are project screens.
- [regression.csv](regression.csv) transcribes the 40 ms measurement tables. Blank THD means insufficient fundamental current. Case 4’s middle window crosses a 41 to 61 kW change, so 51 kW is an average, and its FFT includes a transient.
- [refinement.csv](refinement.csv) transcribes the solver comparison with additional displayed digits where available. Absolute changes were computed before rounding. Extrema of bus magnitude and durations cover 80–240 ms here. Final RMS covers AB only over 200–240 ms. Current and DC peaks use the full run. Both relative tolerance and maximum step changed.
- [Case 32](../images/case32.webp) and [V3 transfer](../images/transfer-v3.webp) are original MATLAB figures. The transfer figure predates V3.1.

Regression checks on these CSVs verify the recorded numbers and their interpretation. To independently generate waveforms, use the MATLAB instructions in the repository README.
