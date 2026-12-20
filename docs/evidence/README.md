# Evidence register

The [V3.1 export](../../matlab/evidence/v31) contains four 240,000-row MAT files at 1 µs intervals, two SLX packages, five MATLAB source files and ten Simscape components. Run `python matlab/current/v31/verify_evidence.py` from the repository root. Python checks [file hashes](SHA256SUMS), parses both SLX packages, compares the embedded controller with the exported source and recomputes [all event statistics](recomputed.csv). The original display table remains a separate comparison target.

All timing counts agree exactly. Voltage and current agree within 0.01 V and 0.01 A. Each row uses the logged PCC state, the norm of the phase voltages, converter currents and the full-run trip maximum. Across the three event windows, magnitude excursion totals were 1.587, 1.407, 0.885 and 0 ms in cases 12, 2, 22 and 32. All trailing RMS durations were zero. Case 32 requires pre-dispatch and a 5 ms load ramp.

Checksums were generated after receipt. They detect file changes but cannot establish which model generated a historical trace. The review did not run MATLAB. V3, V3.1 regression and solver refinement still rely on recorded displays. V2 raw logs are separate.

- [events.csv](events.csv) was parsed from the displayed 12-row comparison. Each row covers the 40 ms starting at the command, with a one-sample feedback delay. The sum of three event windows excludes the gaps. RMS uses the preceding 20 ms of AB, BC and CA. Magnitude is the norm of the three instantaneous phase voltages. The ±10% thresholds are project screens.
- [regression.csv](regression.csv) transcribes the 40 ms measurement tables. Blank THD means insufficient fundamental current. Case 4’s middle window crosses a 41 to 61 kW change, so 51 kW is an average, and its FFT includes a transient.
- [refinement.csv](refinement.csv) transcribes the solver comparison with additional displayed digits where available. Absolute changes were computed before rounding. Extrema of bus magnitude and durations cover 80–240 ms here. Final RMS covers AB only over 200–240 ms. Current and DC peaks use the full run. Both relative tolerance and maximum step changed.
- [Case 32](../images/case32.webp) and [V3 transfer](../images/transfer-v3.webp) are original MATLAB figures. The transfer figure predates V3.1.

Regression checks on these CSVs verify the recorded numbers and their interpretation. To independently generate waveforms, use the MATLAB instructions in the repository README.
